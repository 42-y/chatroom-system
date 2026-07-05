"""
并发压力测试脚本
模拟 50 个客户端同时连接 WebSocket 并发送消息。
"""
import asyncio
import json
import time
import sys
import warnings
from urllib.parse import urlencode

# 修复 Windows GBK 终端编码问题
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

warnings.filterwarnings("ignore")

BASE_URL = "http://localhost:8000"
WS_URL = "ws://localhost:8000/ws"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ── 1. 注册测试用户并获取 token ──────────────────────────────────

async def register_users(count: int) -> list[str]:
    """注册 count 个测试用户，返回 token 列表。"""
    import httpx

    tokens: list[str] = []
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10) as client:
        for i in range(count):
            nick = f"stress{i:04d}"
            email = f"stress{i:04d}@test.com"
            try:
                r = await client.post(
                    "/api/register",
                    json={"nickname": nick, "email": email, "password": "test123"},
                )
                if r.status_code == 201:
                    tokens.append(r.json()["access_token"])
                elif r.status_code == 409:
                    # 用户已存在 → 登录获取 token
                    r2 = await client.post(
                        "/api/login",
                        json={"email": email, "password": "test123"},
                    )
                    tokens.append(r2.json()["access_token"])
                else:
                    log(f"  register user {i} failed: {r.status_code} {r.text}")
            except Exception as e:
                log(f"  register user {i} error: {e}")
        log(f"  已获取 {len(tokens)} 个 token")
    return tokens


# ── 2. 单个客户端任务 ────────────────────────────────────────────

async def client_task(
    client_id: int,
    token: str,
    msg_count: int,
    results: list,
    sem: asyncio.Semaphore,
):
    """
    单个 WebSocket 客户端：
    1. 携带 token 连接
    2. 等待接收历史消息（系统消息）
    3. 连续发送 msg_count 条公聊消息
    4. 统计发送耗时
    """
    uri = f"{WS_URL}?{urlencode({'token': token})}"
    sent = 0
    start_ts = time.perf_counter()

    async with sem:
        try:
            async with websockets.connect(uri, ping_interval=None) as ws:
                # 等待系统推送的历史消息（最多等 3 秒）
                try:
                    await asyncio.wait_for(ws.recv(), timeout=3)
                except asyncio.TimeoutError:
                    pass

                # 连续发送 msg_count 条消息
                for i in range(msg_count):
                    payload = json.dumps({"content": f"msg-{client_id}-{i}"})
                    await ws.send(payload)
                    sent += 1

                elapsed = time.perf_counter() - start_ts
                results.append({"id": client_id, "sent": sent, "elapsed": elapsed})
                # 等待关闭握手完成
                await asyncio.sleep(0.05)

        except Exception as e:
            log(f"  client {client_id} error: {e}")
            results.append({"id": client_id, "sent": sent, "error": str(e)})


# ── 3. 主流程 ────────────────────────────────────────────────────

async def main():
    client_count = 50
    msg_per_client = 100
    concurrency_limit = 50  # 同时连接数上限

    log(f"并发压力测试开始")
    log(f"  客户端数量: {client_count}")
    log(f"  每客户端消息数: {msg_per_client}")
    log(f"  总消息数: {client_count * msg_per_client}")
    log("")

    # 注册 / 获取 token
    log("步骤 1: 注册测试用户…")
    tokens = await register_users(client_count)
    if len(tokens) < client_count:
        log(f"  警告: 只有 {len(tokens)} 个 token，将复用最后一个")
        while len(tokens) < client_count:
            tokens.append(tokens[-1])

    # 启动并发客户端（错开 50ms 起步，避免同时握手）
    log("")
    log("步骤 2: 启动并发客户端…")
    results: list[dict] = []
    sem = asyncio.Semaphore(concurrency_limit)

    total_start = time.perf_counter()

    async def delayed_task(i, token, msg_count):
        await asyncio.sleep(i * 0.05)  # 每个客户端错开 50ms
        await client_task(i, token, msg_count, results, sem)

    tasks = [
        delayed_task(i, tokens[i], msg_per_client)
        for i in range(client_count)
    ]
    await asyncio.gather(*tasks)

    total_elapsed = time.perf_counter() - total_start
    total_sent = sum(r["sent"] for r in results)

    # 汇总统计
    log("")
    log("=" * 50)
    log("测试结果")
    log("=" * 50)

    elapsed_list = [r["elapsed"] for r in results if "elapsed" in r]
    errors = [r for r in results if "error" in r]

    if elapsed_list:
        min_elapsed = min(elapsed_list)
        max_elapsed = max(elapsed_list)
        avg_elapsed = sum(elapsed_list) / len(elapsed_list)
        total_messages = sum(
            [r["sent"] for r in results if "elapsed" in r]
        )
        throughput = total_messages / total_elapsed if total_elapsed > 0 else 0
    else:
        min_elapsed = max_elapsed = avg_elapsed = throughput = 0
        total_messages = 0

    log(f"  总耗时:          {total_elapsed:.2f} s")
    log(f"  成功发送消息数:  {total_messages}")
    log(f"  吞吐量:          {throughput:.0f} msg/s")
    log(f"  每客户端发送耗时:")
    log(f"    最短: {min_elapsed:.3f} s")
    log(f"    最长: {max_elapsed:.3f} s")
    log(f"    平均: {avg_elapsed:.3f} s")
    log(f"  错误数:          {len(errors)}")
    if errors:
        for e in errors[:5]:
            log(f"    client {e['id']}: {e['error']}")

    log("")
    if errors:
        log("结论: 存在错误，请检查服务器日志")
    else:
        log(f"结论: {client_count} 个客户端 x {msg_per_client} 条消息 = {total_messages} 条 [OK]")

    return results


if __name__ == "__main__":
    try:
        import websockets
    except ImportError:
        print("请先安装 websockets 库: pip install websockets")
        sys.exit(1)
    try:
        import httpx
    except ImportError:
        print("请先安装 httpx 库: pip install httpx")
        sys.exit(1)

    asyncio.run(main())
