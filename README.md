# 曲径通室内导航平台

基于微信小程序的室内导航系统，支持跨楼层导航、POI搜索、文字路线指引等功能。

## 项目架构

```
indoor-nav/
├── 后端 (FastAPI + PostgreSQL)
│   ├── main.py              # FastAPI 主应用入口
│   ├── database.py          # SQLAlchemy 数据库连接配置
│   ├── db.py                # 数据库连接信息
│   ├── models.py            # 数据库模型 (Scene, Floor, POI)
│   ├── routers/
│   │   ├── main.py          # API 路由定义
│   │   └── schemas.py       # 请求/响应数据模型
│   └── templates/
│       └── admin.html       # B端管理后台页面
├── 前端 (微信小程序)
│   ├── app.js               # 小程序主应用
│   ├── app.json             # 小程序配置
│   ├── pages/
│   │   ├── map/index        # 地图页面（导航主界面）
│   │   └── search/index     # 搜索页面（POI搜索）
│   ├── images/              # TabBar 图标和底图资源
│   └── utils/               # 工具函数（API请求、配置）
├── uploads/                 # 上传的地图文件存储目录
└── requirements.txt         # Python 依赖清单
```

## 技术栈

| 层级 | 技术 | 版本要求 |
|------|------|----------|
| 后端框架 | FastAPI | >= 0.100.0 |
| 数据库 | PostgreSQL | - |
| ORM | SQLAlchemy | >= 2.0.0 |
| 异步驱动 | asyncpg | >= 0.28.0 |
| 服务器 | Uvicorn | >= 0.23.0 |
| 前端框架 | 微信小程序 | - |

## 快速开始

### 1. 环境要求

- Python 3.10+
- PostgreSQL 13+
- 微信开发者工具

### 2. 安装依赖

```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 3. 数据库配置

修改 `db.py` 文件中的数据库连接信息：

```python
DATABASE_CONFIG = {
    "user": "postgres",
    "password": "your_password",
    "host": "localhost",
    "port": 5432,
    "database": "your_database"
}
```

### 4. 初始化数据库

```bash
# 运行测试数据初始化（可选）
python init_data.py
```

### 5. 启动后端服务

```bash
uvicorn main:app --host 0.0.0.0 --port 8003 --reload
```

- API 地址: `http://localhost:8003`
- 文档地址: `http://localhost:8003/docs`
- 管理后台: `http://localhost:8003/admin`

### 6. 微信小程序开发

1. 打开微信开发者工具
2. 导入项目目录
3. 修改 `app.js` 中的 `apiBaseUrl` 为后端地址

## API 接口

### 场景与楼层

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/scenes/{scene_id}` | GET | 获取场景及楼层列表 |

### POI 管理

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/floors/{floor_id}/pois` | GET | 获取楼层 POI 列表 |
| `/api/scenes/{scene_id}/search?keyword=xxx` | GET | 搜索 POI |

### 管理后台

| 接口 | 方法 | 说明 |
|------|------|------|
| `/admin` | GET | 管理后台首页 |
| `/admin/scenes` | GET/POST | 场景管理 |
| `/admin/floor/{floor_id}/pois` | GET | 获取楼层 POI（管理端） |
| `/admin/poi` | POST | 创建 POI |
| `/admin/poi/{poi_id}` | PUT/DELETE | 更新/删除 POI |

## 数据库表结构

### scene（场景表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| name | VARCHAR | 场景名称 |
| scene_type | VARCHAR | 场景类型 (mall/hospital/office) |
| default_start_name | VARCHAR | 默认起点名称 |

### floor（楼层表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| scene_id | INT | 所属场景 ID |
| floor_name | VARCHAR | 楼层名称 (1F/2F/B1) |
| map_image_url | VARCHAR | 底图图片 URL |
| is_active | BOOLEAN | 是否启用 |

### poi（兴趣点表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| floor_id | INT | 所属楼层 ID |
| name | VARCHAR | POI 名称 |
| aliases | VARCHAR | 别名（逗号分隔） |
| category | VARCHAR | 类别 (food/toilet/shop/atm/elevator) |
| x_coord | FLOAT | X 坐标（百分比） |
| y_coord | FLOAT | Y 坐标（百分比） |
| description | VARCHAR | 描述信息 |
| text_guide | VARCHAR | 文字导航话术 |

## 功能特性

### 用户端（微信小程序）
- ✅ 地图展示与 POI 标记
- ✅ 跨楼层导航提示
- ✅ POI 搜索功能
- ✅ 文字路线指引
- ✅ 起点确认弹窗

### 管理端（Web）
- ✅ 场景与底图管理
- ✅ OCR 拍照识别
- ✅ 可视化 POI 打点
- ✅ POI 数据 CRUD 管理

## 配置说明

### 小程序配置 (`app.js`)

```javascript
App({
  globalData: {
    apiBaseUrl: 'http://localhost:8003',  // 后端 API 地址
    sceneId: 1,                           // 默认场景 ID
    currentFloorId: 1,                    // 默认楼层 ID
    selectedPoi: null                     // 当前选中的 POI
  }
})
```

### 后端配置

- **端口**: 默认 8003
- **静态文件**: `/uploads` 目录用于存储上传的地图图片
- **CORS**: 已配置允许跨域访问

## 部署

### 开发环境

```bash
uvicorn main:app --host 0.0.0.0 --port 8003 --reload
```

### 生产环境

```bash
# 使用 Gunicorn
gunicorn -c gunicorn_conf.py main:app
```

## 注意事项

1. **微信小程序域名白名单**: 生产环境需在微信公众平台配置合法域名
2. **HTTPS 要求**: 微信小程序要求所有接口使用 HTTPS
3. **数据库权限**: 确保数据库用户有读写权限
4. **文件上传**: 上传目录需有写入权限

## License

MIT
