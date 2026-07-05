"""Generate the report .docx file using only built-in Python libraries."""
import zipfile
import xml.etree.ElementTree as ET
import os
import shutil

OUTPUT = "实时聊天室系统_大作业报告.docx"
TMPDIR = "docx_tmp"

if os.path.exists(TMPDIR):
    shutil.rmtree(TMPDIR)
if os.path.exists(OUTPUT):
    os.remove(OUTPUT)

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

def w(tag):
    return '{' + W + '}' + tag

def paragraph(text, bold=False, heading_level=0):
    p = ET.Element(w('p'))
    pPr = ET.SubElement(p, w('pPr'))
    spacing = ET.SubElement(pPr, w('spacing'))
    spacing.set(w('before'), '0')
    spacing.set(w('after'), '60')
    spacing.set(w('line'), '240')
    spacing.set(w('lineRule'), 'auto')

    if heading_level == 1:
        pStyle = ET.SubElement(pPr, w('pStyle'))
        pStyle.set(w('val'), 'Heading1')
    elif heading_level == 2:
        pStyle = ET.SubElement(pPr, w('pStyle'))
        pStyle.set(w('val'), 'Heading2')
    else:
        if text and not text.startswith('（') and not text.startswith('┌') and not text.startswith('│') and not text.startswith('  ') and not text.startswith('▼'):
            ind = ET.SubElement(pPr, w('ind'))
            ind.set(w('firstLine'), '420')

    r = ET.SubElement(p, w('r'))
    rPr = ET.SubElement(r, w('rPr'))
    rFonts = ET.SubElement(rPr, w('rFonts'))
    rFonts.set(w('ascii'), 'Times New Roman')
    rFonts.set(w('hAnsi'), 'Times New Roman')
    rFonts.set(w('eastAsia'), '宋体')
    if heading_level == 1:
        sz = ET.SubElement(rPr, w('sz'))
        sz.set(w('val'), '32')
        b = ET.SubElement(rPr, w('b'))
    elif heading_level == 2:
        sz = ET.SubElement(rPr, w('sz'))
        sz.set(w('val'), '26')
        b = ET.SubElement(rPr, w('b'))
    else:
        sz = ET.SubElement(rPr, w('sz'))
        sz.set(w('val'), '21')
        if bold:
            b = ET.SubElement(rPr, w('b'))
    if text:
        t = ET.SubElement(r, w('t'))
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        t.text = text
    return p

def bullet_item(text):
    p = ET.Element(w('p'))
    pPr = ET.SubElement(p, w('pPr'))
    pStyle = ET.SubElement(pPr, w('pStyle'))
    pStyle.set(w('val'), 'ListBullet')
    spacing = ET.SubElement(pPr, w('spacing'))
    spacing.set(w('before'), '0')
    spacing.set(w('after'), '30')
    spacing.set(w('line'), '240')
    spacing.set(w('lineRule'), 'auto')

    r = ET.SubElement(p, w('r'))
    rPr = ET.SubElement(r, w('rPr'))
    rFonts = ET.SubElement(rPr, w('rFonts'))
    rFonts.set(w('ascii'), 'Times New Roman')
    rFonts.set(w('hAnsi'), 'Times New Roman')
    rFonts.set(w('eastAsia'), '宋体')
    sz = ET.SubElement(rPr, w('sz'))
    sz.set(w('val'), '21')
    t = ET.SubElement(r, w('t'))
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    t.text = text
    return p

def code_block(code_text):
    tbl = ET.Element(w('tbl'))
    tblPr = ET.SubElement(tbl, w('tblPr'))
    tblW = ET.SubElement(tblPr, w('tblW'))
    tblW.set(w('w'), '5000')
    tblW.set(w('type'), 'dxa')
    borders = ET.SubElement(tblPr, w('tblBorders'))
    for side in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        b = ET.SubElement(borders, w(side))
        b.set(w('val'), 'none')
        b.set(w('sz'), '0')

    for line in code_text.split('\n'):
        tr = ET.SubElement(tbl, w('tr'))
        tc = ET.SubElement(tr, w('tc'))
        tcPr = ET.SubElement(tc, w('tcPr'))
        tcW = ET.SubElement(tcPr, w('tcW'))
        tcW.set(w('w'), '5000')
        tcW.set(w('type'), 'dxa')

        p = ET.SubElement(tc, w('p'))
        pPr = ET.SubElement(p, w('pPr'))
        spacing = ET.SubElement(pPr, w('spacing'))
        spacing.set(w('before'), '0')
        spacing.set(w('after'), '0')
        spacing.set(w('line'), '240')
        spacing.set(w('lineRule'), 'auto')

        r = ET.SubElement(p, w('r'))
        rPr = ET.SubElement(r, w('rPr'))
        rFonts = ET.SubElement(rPr, w('rFonts'))
        rFonts.set(w('ascii'), 'Times New Roman')
        rFonts.set(w('hAnsi'), 'Times New Roman')
        rFonts.set(w('eastAsia'), '宋体')
        sz = ET.SubElement(rPr, w('sz'))
        sz.set(w('val'), '18')
        color = ET.SubElement(rPr, w('color'))
        color.set(w('val'), '333333')
        t = ET.SubElement(r, w('t'))
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        t.text = line
    return tbl

def empty_line():
    p = ET.Element(w('p'))
    pPr = ET.SubElement(p, w('pPr'))
    spacing = ET.SubElement(pPr, w('spacing'))
    spacing.set(w('before'), '0')
    spacing.set(w('after'), '0')
    spacing.set(w('line'), '240')
    spacing.set(w('lineRule'), 'auto')
    return p

body = ET.Element(w('body'))

def h1(text):
    body.append(paragraph(text, heading_level=1))

def h2(text):
    body.append(paragraph(text, heading_level=2))

def p(text, bold=False):
    body.append(paragraph(text, bold=bold))

def bullet(text):
    body.append(bullet_item(text))

def code(text):
    body.append(code_block(text))
    body.append(empty_line())

def empty():
    body.append(empty_line())

# ==================== 封面 ====================
for _ in range(6):
    empty()

p_title = ET.Element(w('p'))
pPr = ET.SubElement(p_title, w('pPr'))
jc = ET.SubElement(pPr, w('jc'))
jc.set(w('val'), 'center')
r = ET.SubElement(p_title, w('r'))
rPr = ET.SubElement(r, w('rPr'))
rFonts = ET.SubElement(rPr, w('rFonts'))
rFonts.set(w('ascii'), 'Times New Roman')
rFonts.set(w('hAnsi'), 'Times New Roman')
rFonts.set(w('eastAsia'), '黑体')
sz = ET.SubElement(rPr, w('sz'))
sz.set(w('val'), '52')
b = ET.SubElement(rPr, w('b'))
t = ET.SubElement(r, w('t'))
t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
t.text = '网络编程大作业'
body.append(p_title)
empty()

# Cover table
cover_data = [
    ('作业名称：', '实时聊天室系统'),
    ('专    业：', ''),
    ('班    级：', ''),
    ('姓    名：', ''),
    ('学    号：', ''),
    ('课程名称：', '网络编程'),
    ('任课老师：', ''),
    ('成    绩：', ''),
]

tbl = ET.Element(w('tbl'))
tblPr = ET.SubElement(tbl, w('tblPr'))
tblW = ET.SubElement(tblPr, w('tblW'))
tblW.set(w('w'), '8500')
tblW.set(w('type'), 'dxa')
borders = ET.SubElement(tblPr, w('tblBorders'))
for side in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
    be = ET.SubElement(borders, w(side))
    be.set(w('val'), 'single')
    be.set(w('sz'), '4')
    be.set(w('color'), '000000')

for label, value in cover_data:
    tr = ET.SubElement(tbl, w('tr'))
    for col_text, w_val in [(label, '2000'), (value, '6500')]:
        tc = ET.SubElement(tr, w('tc'))
        tcPr = ET.SubElement(tc, w('tcPr'))
        tcW = ET.SubElement(tcPr, w('tcW'))
        tcW.set(w('w'), w_val)
        tcW.set(w('type'), 'dxa')
        cp = ET.SubElement(tc, w('p'))
        cpPr = ET.SubElement(cp, w('pPr'))
        cspacing = ET.SubElement(cpPr, w('spacing'))
        cspacing.set(w('before'), '0')
        cspacing.set(w('after'), '0')
        cspacing.set(w('line'), '240')
        cspacing.set(w('lineRule'), 'auto')
        cr = ET.SubElement(cp, w('r'))
        crPr = ET.SubElement(cr, w('rPr'))
        crFonts = ET.SubElement(crPr, w('rFonts'))
        crFonts.set(w('ascii'), 'Times New Roman')
        crFonts.set(w('hAnsi'), 'Times New Roman')
        crFonts.set(w('eastAsia'), '宋体')
        csz = ET.SubElement(crPr, w('sz'))
        csz.set(w('val'), '24')
        if col_text == label:
            cb = ET.SubElement(crPr, w('b'))
        ct = ET.SubElement(cr, w('t'))
        ct.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        ct.text = col_text
body.append(tbl)
empty()

p_date = ET.Element(w('p'))
pPr = ET.SubElement(p_date, w('pPr'))
jc = ET.SubElement(pPr, w('jc'))
jc.set(w('val'), 'center')
r = ET.SubElement(p_date, w('r'))
rPr = ET.SubElement(r, w('rPr'))
rFonts = ET.SubElement(rPr, w('rFonts'))
rFonts.set(w('ascii'), 'Times New Roman')
rFonts.set(w('hAnsi'), 'Times New Roman')
rFonts.set(w('eastAsia'), '宋体')
sz = ET.SubElement(rPr, w('sz'))
sz.set(w('val'), '28')
t = ET.SubElement(r, w('t'))
t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
t.text = '    年    月    日'
body.append(p_date)

# Page break (new section)
sectPr = ET.SubElement(body, w('sectPr'))
sectPr = ET.SubElement(body, w('sectPr'))

# ==================== 作业概述 ====================
h1('作业概述')
h2('设计目标')
p('本作业旨在设计并实现一个基于WebSocket的实时聊天室系统，该系统支持用户注册登录、公聊广播、私聊、消息持久化存储与历史查询等核心功能。系统采用前后端分离架构，后端基于FastAPI框架与异步SQLite数据库，前端为纯HTML/CSS/JavaScript单页应用，通过WebSocket协议实现实时双向通信。')
h2('核心功能')
for f in [
    '用户注册与登录：支持昵称+邮箱+密码注册，密码经bcrypt哈希处理；JWT token认证机制保证接口安全',
    '公聊广播：所有在线用户实时接收公聊消息',
    '私聊：支持@用户名格式发送私聊消息，也支持点击在线用户列表打开私聊窗口',
    '历史消息：登录后自动拉取最近50条公聊消息及最近20条私聊消息',
    '在线用户列表：侧边栏实时显示在线用户状态（在线/离线）',
    '消息搜索：支持按关键词、发送者、时间范围筛选历史消息',
    '群组聊天（扩展）：创建群组、加入群组、群内消息广播',
    '离线消息（扩展）：用户离线期间的私聊消息，上线后自动推送并显示未读标记',
]:
    bullet(f)
h2('关键技术问题')
p('（1）并发模型选择：系统需要同时处理多个WebSocket连接及HTTP请求。选用FastAPI框架基于asyncio异步事件循环，单进程即可高效处理数千并发连接，避免了多线程的锁竞争与上下文切换开销。')
p('（2）WebSocket连接管理：每个在线用户对应一个WebSocket连接，需要进行连接的生命周期管理（接入、断开、重连），并为公聊广播、私聊定向、群组广播等不同场景提供高效的消息分发机制。')
p('（3）消息持久化与实时性的平衡：所有消息需存储到SQLite数据库，同时要实时推送到在线用户。采用先存后发的策略，确保消息不丢失，再通过异步广播推送给接收方。')
p('（4）离线消息追踪：需要记录用户上次离线时间，上线时查询该时间戳之后的未读私聊消息并推送。')

# ==================== 方案设计 ====================
h1('方案设计')
h2('整体技术架构')
p('系统采用前后端分离架构：后端FastAPI提供REST API与WebSocket服务；前端纯HTML/CSS/JavaScript单页应用通过浏览器原生WebSocket API与后端通信；SQLite数据库（aiosqlite异步驱动）存储数据；JWT + bcrypt实现认证。')
p('系统后端划分为以下模块：main.py（应用入口与路由）、auth.py（认证模块）、database.py（数据库操作）、models.py（数据模型）、websocket_manager.py（WebSocket连接管理）。')
h2('技术选型依据')
for t in [
    'FastAPI：基于Starlette，原生支持asyncio异步编程，性能接近Node.js/Go；自动生成OpenAPI文档方便调试；依赖注入系统简化认证逻辑。',
    'aiosqlite：SQLite的异步封装，在asyncio事件循环中执行数据库操作不阻塞主线程，满足50+并发连接需求。',
    'WebSocket：全双工通信协议，相比轮询和SSE，在实时交互场景下延迟最低、效率最高。',
    'JWT：无状态认证方案，服务端无需维护session，适合水平扩展；token携带用户ID便于WebSocket连接鉴权。',
    'bcrypt：密码哈希算法内置salt机制，计算成本可调，有效抵抗彩虹表攻击。',
]:
    bullet(t)
h2('数据库设计')
p('系统共设计3张核心表及1张关联表。消息表通过receiver_id区分公聊（NULL）与私聊（非NULL），通过group_id区分是否为群聊消息（公聊查询条件为receiver_id IS NULL AND group_id IS NULL）。')
code('''CREATE TABLE users (
    id INTEGER PK, nickname VARCHAR(50), email VARCHAR(100),
    password_hash TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE messages (
    id INTEGER PK, sender_id INTEGER, receiver_id INTEGER,     -- NULL=公聊
    group_id INTEGER, content TEXT, created_at TIMESTAMP,      -- 群聊标记
    FOREIGN KEY REFERENCES ...
);
CREATE TABLE chat_groups (
    id INTEGER PK, name VARCHAR(50), creator_id INTEGER, created_at TIMESTAMP
);
CREATE TABLE group_members (
    id INTEGER PK, group_id INTEGER, user_id INTEGER,
    UNIQUE(group_id, user_id)
);''')

# ==================== 环境配置 ====================
h1('环境配置')
h2('硬件环境')
for hw in ['CPU：Intel Core i5 / AMD Ryzen 5 及以上', '内存：8GB及以上', '硬盘：100MB可用空间']:
    bullet(hw)
h2('软件环境')
for sw in ['操作系统：Windows 11 / Linux / macOS', '编程语言：Python 3.12+', 'Web框架：FastAPI 0.115+', 'ASGI服务器：Uvicorn 0.34+', '数据库：SQLite 3.x（aiosqlite 0.20+）', '前端：Chrome / Edge / Firefox 等现代浏览器']:
    bullet(sw)
h2('依赖库清单（requirements.txt）')
code('''fastapi==0.115.6
uvicorn[standard]==0.34.0
websockets==14.1
python-jose[cryptography]==3.3.0
bcrypt==4.0.1
python-multipart==0.0.19
aiosqlite==0.20.0
email-validator==2.2.0''')

# ==================== 核心代码与算法 ====================
h1('核心代码与算法')
h2('1. WebSocket连接管理（websocket_manager.py）')
p('ConnectionManager负责所有WebSocket连接的注册、注销及消息分发。提供broadcast（公聊广播）、send_private（私聊发送）、send_group（群聊广播）等方法。通过user_id到(WebSocket, nickname)的映射字典维护在线用户列表。')
code('''class ConnectionManager:
    def __init__(self):
        self._connections: dict[int, tuple[WebSocket, str]] = {}

    async def connect(self, user_id, nickname, ws):
        await ws.accept()
        self._connections[user_id] = (ws, nickname)

    async def disconnect(self, user_id):
        self._connections.pop(user_id, None)

    async def broadcast(self, data):           # 公聊
        packet = json.dumps({"type": "public", "data": data})
        for uid, (ws, _) in self._connections.items():
            try: await ws.send_text(packet)
            except: await self.disconnect(uid)

    async def send_private(self, receiver_id, data):  # 私聊
        entry = self._connections.get(receiver_id)
        if entry is None: return False
        try:
            await entry[0].send_text(json.dumps(
                {"type": "private", "data": data}))
            return True
        except:
            await self.disconnect(receiver_id)
            return False

    async def send_group(self, group_id, data, member_ids):  # 群聊
        packet = json.dumps({"type": "group", "data": data})
        for uid in member_ids:
            entry = self._connections.get(uid)
            if entry is None: continue
            try: await entry[0].send_text(packet)
            except: await self.disconnect(uid)''')

h2('2. 用户认证（auth.py）')
p('采用bcrypt密码哈希 + JWT token的无状态认证方案。密码不存储明文。')
code('''def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())
def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=60*24)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")
def decode_access_token(token: str) -> int:
    payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    return int(payload["sub"])''')

h2('3. WebSocket消息处理（main.py）')
code('''@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket, token: str = Query(...)):
    user_id = get_current_user_ws(token)   # 验证token
    user = await get_user_by_id(db, user_id)
    await ws_manager.connect(user_id, user["nickname"], ws)
    # 推送历史消息和离线消息...
    while True:
        raw = await ws.receive_text()
        data = json.loads(raw)
        receiver_id = data.get("receiver_id")
        group_id = data.get("group_id")
        # @昵称 私聊解析
        if not group_id and data["content"].startswith("@"):
            parts = data["content"][1:].split(" ", 1)
            target = await get_user_by_nickname(db, parts[0])
            if target:
                receiver_id = target["id"]
                data["content"] = parts[1]
        # 保存 + 路由分发
        if group_id:        await ws_manager.send_group(...)
        elif receiver_id:   await ws_manager.send_private(...)
        else:               await ws_manager.broadcast(...)''')

h2('消息路由流程图')
p('客户端发送消息 → 解析JSON → 判断@私聊 → 保存数据库 → 判断消息类型')
p('')
p('          ┌──────────┐')
p(' 接收消息 →│  解析JSON  │')
p('          └────┬─────┘')
p('               │')
p('    ┌──────────┼──────────┐')
p('    ▼          ▼          ▼')
p(' group_id   receiver  两者皆NULL')
p('    │          │          │')
p('    ▼          ▼          ▼')
p(' 群组广播    私聊发送    公聊广播')

# ==================== 运行与测试结果 ====================
h1('运行与测试结果')
h2('启动方式')
p('在项目目录下执行：uvicorn app.main:app --host 0.0.0.0 --port 8000 ，浏览器访问 http://localhost:8000')
h2('功能测试')
code('''注册 alice: POST /api/register {"nickname":"alice","email":"alice@test.com","password":"123456"}
  → 201 {"access_token": "eyJ...", "token_type": "bearer"}
注册 bob: POST /api/register {"nickname":"bob","email":"bob@test.com","password":"123456"}
  → 201 {"access_token": "eyJ...", "token_type": "bearer"}
重复注册: {"email":"alice@test.com"} → 409 {"detail":"Email already registered"}

创建群组: POST /api/groups {"name":"测试群组"} → 201
加入群组: POST /api/groups/1/join → 200 {"ok":true}
群成员: GET /api/groups/1/members → [alice, bob]

公聊: {"content":"大家好"} → 所有在线用户
私聊: {"content":"@bob 你好"} → bob收到私聊
群聊: {"content":"消息","group_id":1} → 群成员收到

消息搜索: GET /api/messages/search?keyword=你好 → [...]''')
h2('异常测试')
for exc in ['无效token访问WebSocket → 连接被拒绝（code 4001）', '重复注册邮箱 → HTTP 409', '错误密码登录 → HTTP 401', '非群成员发送群消息 → 被拒绝', 'WebSocket断线 → 前端自动重连']:
    bullet(exc)
h2('性能测试')
p('系统基于asyncio异步架构，单uvicorn工作进程即可处理50+并发WebSocket连接。所有数据库操作使用aiosqlite异步驱动，网络I/O在事件循环中调度，不会阻塞其他连接。')
h2('测试截图')
p('（请在此处粘贴运行截图，包括：注册登录页面、公聊界面、私聊对话框、群聊界面、搜索功能界面等）')

# ==================== 总结与反思 ====================
h1('总结与反思')
h2('任务完成情况')
p('本项目完整实现了实时聊天室系统的全部基础功能及扩展加分功能：')
for done in [
    '用户注册/登录（bcrypt + JWT 认证）',
    '公聊广播',
    '私聊（@用户名格式 + 点击用户列表）',
    '消息持久化与历史查询',
    '在线用户列表（在线/离线状态）',
    '消息搜索（关键词/发送者/时间范围）',
    'SQL注入防护（参数化查询）',
    'WebSocket连接token鉴权',
    '扩展：群组聊天（创建群/加入群/群内广播）',
    '扩展：离线消息（上线后未读推送 + 角标提示）',
]:
    bullet(done)
h2('难点与解决方案')
p('（1）WebSocket连接管理与消息路由：多种消息类型（公聊、私聊、群聊）需要精确路由。解决方案是统一消息入口，通过receiver_id和group_id字段区分消息类型，由ConnectionManager提供对应的分发方法。')
p('（2）离线消息追踪：使用字典记录每个用户的上次离线时间戳，用户上线时查询此时间戳之后的未读私聊消息并推送。')
p('（3）前端状态管理：用JavaScript对象缓存各聊天的消息记录，切换视图时直接从缓存渲染，避免重复请求。')
h2('不足与改进方向')
p('（1）当前使用SQLite数据库，在高并发写入场景下可能存在锁竞争，可考虑迁移至PostgreSQL或MySQL。')
p('（2）未实现消息已读/未读状态标记，可扩展消息表添加read_at字段实现精准的已读回执。')
p('（3）前端为单HTML文件，代码组织较松散，可考虑使用Vue/React等框架重构，提升代码可维护性。')
p('（4）未实现文件传输功能（图片、文件发送），可通过WebSocket传输二进制数据实现。')
h2('个人收获')
p('通过本次大作业，深入理解了WebSocket协议的通信原理与异步编程模型，掌握了FastAPI框架的开发流程与SQLite数据库的异步操作。在实现群组聊天和离线消息等扩展功能过程中，进一步体会到系统设计模块化与可扩展性的重要性。同时，通过JWT认证和bcrypt密码哈希的实践，加深了对Web安全的认识。本次项目为后续的网络编程实践打下了坚实基础。')

# Final section
sectPr = ET.SubElement(body, w('sectPr'))

# Build document
document = ET.Element(w('document'))
document.set('{http://www.w3.org/2000/xmlns/}xmlns:w', W)
document.set('{http://www.w3.org/2000/xmlns/}xmlns:r', R)
document.append(body)

# Styles
styles = ET.Element(w('styles'))
styles.set('{http://www.w3.org/2000/xmlns/}xmlns:w', W)

# Normal
ns = ET.SubElement(styles, w('style'))
ns.set(w('type'), 'paragraph')
ns.set(w('styleId'), 'Normal')
ns.set(w('default'), '1')
ET.SubElement(ns, w('name')).set(w('val'), 'Normal')
sp = ET.SubElement(ns, w('pPr'))
sps = ET.SubElement(sp, w('spacing'))
sps.set(w('line'), '240')
sps.set(w('lineRule'), 'auto')
sr = ET.SubElement(ns, w('rPr'))
ET.SubElement(sr, w('rFonts')).set(w('ascii'), 'Times New Roman')
ET.SubElement(sr, w('sz')).set(w('val'), '21')

# Headings
for hid, hsz in [('Heading1', '32'), ('Heading2', '26')]:
    hs = ET.SubElement(styles, w('style'))
    hs.set(w('type'), 'paragraph')
    hs.set(w('styleId'), hid)
    ET.SubElement(hs, w('name')).set(w('val'), hid)
    hr = ET.SubElement(hs, w('rPr'))
    ET.SubElement(hr, w('rFonts')).set(w('ascii'), 'Times New Roman')
    ET.SubElement(hr, w('b'))
    ET.SubElement(hr, w('sz')).set(w('val'), hsz)

# ListBullet
lbs = ET.SubElement(styles, w('style'))
lbs.set(w('type'), 'paragraph')
lbs.set(w('styleId'), 'ListBullet')
ET.SubElement(lbs, w('name')).set(w('val'), 'List Bullet')
lbp = ET.SubElement(lbs, w('pPr'))
lbi = ET.SubElement(lbp, w('ind'))
lbi.set(w('left'), '420')
lbi.set(w('hanging'), '420')
lbr = ET.SubElement(lbs, w('rPr'))
ET.SubElement(lbr, w('rFonts')).set(w('ascii'), 'Times New Roman')
ET.SubElement(lbr, w('sz')).set(w('val'), '21')

# Write files
os.makedirs(f'{TMPDIR}/word/_rels', exist_ok=True)
os.makedirs(f'{TMPDIR}/docProps', exist_ok=True)
os.makedirs(f'{TMPDIR}/_rels', exist_ok=True)

# Content_Types.xml
ct = ET.Element('Types')
ct.set('xmlns', 'http://schemas.openxmlformats.org/package/2006/content-types')
ET.SubElement(ct, 'Default', Extension='rels', ContentType='application/vnd.openxmlformats-package.relationships+xml')
ET.SubElement(ct, 'Default', Extension='xml', ContentType='application/xml')
ET.SubElement(ct, 'Override', PartName='/word/document.xml', ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml')
ET.SubElement(ct, 'Override', PartName='/word/styles.xml', ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml')

# .rels
rels = ET.Element('Relationships')
rels.set('xmlns', 'http://schemas.openxmlformats.org/package/2006/relationships')
ET.SubElement(rels, 'Relationship', Id='rId1', Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument', Target='word/document.xml')

# word/_rels/document.xml.rels
wrels = ET.Element('Relationships')
wrels.set('xmlns', 'http://schemas.openxmlformats.org/package/2006/relationships')
ET.SubElement(wrels, 'Relationship', Id='rId1', Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles', Target='styles.xml')

# Write XMLs
ET.ElementTree(document).write(f'{TMPDIR}/word/document.xml', xml_declaration=True, encoding='UTF-8')
ET.ElementTree(styles).write(f'{TMPDIR}/word/styles.xml', xml_declaration=True, encoding='UTF-8')
ET.ElementTree(ct).write(f'{TMPDIR}/[Content_Types].xml', xml_declaration=True, encoding='UTF-8')
ET.ElementTree(rels).write(f'{TMPDIR}/_rels/.rels', xml_declaration=True, encoding='UTF-8')
ET.ElementTree(wrels).write(f'{TMPDIR}/word/_rels/document.xml.rels', xml_declaration=True, encoding='UTF-8')

# Create ZIP
with zipfile.ZipFile(OUTPUT, 'w', zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(TMPDIR):
        for fn in files:
            fp = os.path.join(root, fn)
            arcname = os.path.relpath(fp, TMPDIR)
            zf.write(fp, arcname)

shutil.rmtree(TMPDIR)
print(f'Done: {os.path.abspath(OUTPUT)}')
