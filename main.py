import math
import os
import uuid
from fastapi import FastAPI, Query, Request, Depends, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from db import DATABASE_CONFIG

# 导入新的多租户架构相关模块
from database import init_db, get_db
from routers.main import router as api_router
from models import Scene, Floor, POI

# 旧的数据库连接（用于兼容原有功能）
database_url = (
    f"postgresql+asyncpg://{DATABASE_CONFIG['user']}:{DATABASE_CONFIG['password']}"
    f"@{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}"
)

engine = create_async_engine(database_url)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

app = FastAPI(title="曲径通室内导航平台 API", version="2.0.0")

# 挂载静态文件服务（上传的图片）
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# 挂载 images 目录作为静态文件（兼容旧数据）
app.mount("/images", StaticFiles(directory="images"), name="images")

# 挂载多租户 API 路由
app.include_router(api_router)

# 启动时初始化数据库
@app.on_event("startup")
async def startup_event():
    await init_db()

KEYWORD_MAP = {
    "厕所": "toilet",
    "卫生间": "toilet",
    "wc": "toilet",
    "ATM": "atm",
    "自动取款机": "atm",
    "餐饮": "shop",
    "吃饭": "shop",
    "餐厅": "shop",
    "入口": "entrance",
    "大门": "entrance",
    "电梯": "elevator",
    "扶梯": "elevator"
}


@app.get("/")
async def root():
    return {"message": "欢迎来到曲径通室内导航平台 API"}


# ============ 原有接口（兼容旧版） ============

@app.get("/locations", response_model=list)
async def get_locations():
    async with async_session() as session:
        result = await session.execute(
            text("SELECT id, name, floor, x, y, type FROM locations")
        )
        locations = []
        for row in result.fetchall():
            locations.append({
                "id": row.id,
                "name": row.name,
                "floor": row.floor,
                "x": row.x,
                "y": row.y,
                "type": row.type
            })
        return locations


@app.get("/nearest")
async def get_nearest_location(
    my_x: float = Query(..., description="用户的X坐标"),
    my_y: float = Query(..., description="用户的Y坐标"),
    my_floor: int = Query(1, description="用户所在楼层"),
    type: str = Query(None, description="地点类型筛选"),
    keyword: str = Query(None, description="搜索关键词")
):
    search_type = type
    search_keyword = keyword
    
    if keyword:
        search_keyword = keyword
        for kw, mapped_type in KEYWORD_MAP.items():
            if keyword in kw or kw in keyword:
                search_type = mapped_type
                break
    
    async with async_session() as session:
        query_conditions = ["floor = :floor"]
        query_params = {"floor": my_floor}
        
        if search_type:
            query_conditions.append("type = :type")
            query_params["type"] = search_type
        
        if search_keyword:
            query_conditions.append("(name ILIKE :keyword OR aliases ILIKE :keyword)")
            query_params["keyword"] = f"%{search_keyword}%"
        
        query = text(f"SELECT id, name, aliases, floor, x, y, type FROM locations WHERE {' AND '.join(query_conditions)}")
        result = await session.execute(query, query_params)
        
        nearest_location = None
        min_distance = float('inf')
        
        for row in result.fetchall():
            distance = abs(row.x - my_x) + abs(row.y - my_y)
            if distance < min_distance:
                min_distance = distance
                walking_time = int(distance)
                nearest_location = {
                    "id": row.id,
                    "name": row.name,
                    "floor": row.floor,
                    "x": row.x,
                    "y": row.y,
                    "type": row.type,
                    "distance": round(distance, 2),
                    "walking_time": walking_time
                }
        
        if nearest_location:
            return {
                "message": "找到最近的地点",
                "nearest_location": nearest_location,
                "found_in_other_floor": False,
                "target_floor": None
            }
        else:
            other_floor_location = None
            min_distance = float('inf')
            
            other_conditions = []
            other_params = {}
            
            if search_type:
                other_conditions.append("type = :type")
                other_params["type"] = search_type
            
            if search_keyword:
                other_conditions.append("(name ILIKE :keyword OR aliases ILIKE :keyword)")
                other_params["keyword"] = f"%{search_keyword}%"
            
            if other_conditions:
                other_query = text(f"SELECT id, name, aliases, floor, x, y, type FROM locations WHERE {' AND '.join(other_conditions)} ORDER BY floor")
            else:
                other_query = text("SELECT id, name, aliases, floor, x, y, type FROM locations ORDER BY floor")
            
            other_result = await session.execute(other_query, other_params)
            
            for row in other_result.fetchall():
                distance = abs(row.x - my_x) + abs(row.y - my_y)
                if distance < min_distance:
                    min_distance = distance
                    walking_time = int(distance)
                    other_floor_location = {
                        "id": row.id,
                        "name": row.name,
                        "floor": row.floor,
                        "x": row.x,
                        "y": row.y,
                        "type": row.type,
                        "distance": round(distance, 2),
                        "walking_time": walking_time
                    }
            
            if other_floor_location:
                floor_str = f"{other_floor_location['floor']}F"
                return {
                    "message": f"该楼层暂无{keyword or search_type or '服务'}，但在 {floor_str} 发现了最近的地点",
                    "nearest_location": other_floor_location,
                    "found_in_other_floor": True,
                    "target_floor": floor_str
                }
            else:
                return {"message": "未找到相关地点，试试换个关键词？", "found_in_other_floor": False, "target_floor": None}


@app.get("/nearby-landmarks")
async def get_nearby_landmarks(
    x: float = Query(50.0, description="用户粗略X坐标"),
    y: float = Query(50.0, description="用户粗略Y坐标")
):
    async with async_session() as session:
        result = await session.execute(
            text("""
                SELECT id, name, floor, x, y, type 
                FROM locations 
                WHERE type IN ('entrance', 'elevator', 'shop')
                ORDER BY ABS(x - :x) + ABS(y - :y)
                LIMIT 5
            """),
            {"x": x, "y": y}
        )
        
        landmarks = []
        for row in result.fetchall():
            landmarks.append({
                "id": row.id,
                "name": row.name,
                "floor": row.floor,
                "x": row.x,
                "y": row.y,
                "type": row.type
            })
        
        return {"landmarks": landmarks}


@app.get("/map", response_class=HTMLResponse)
async def get_map():
    html_content = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>曲径通室内导航平台</title>
    <script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
    <style>
        body {
            margin: 0;
            padding: 20px;
            font-family: 'Microsoft YaHei', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 16px;
            padding: 30px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        }
        h1 {
            text-align: center;
            color: #333;
            margin-bottom: 20px;
            font-size: 28px;
        }
        #chart {
            width: 100%;
            height: 600px;
            border-radius: 12px;
        }
        .info-panel {
            margin-top: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
            font-size: 14px;
        }
        .info-panel h3 {
            margin: 0 0 10px 0;
            color: #666;
        }
        .legend {
            display: flex;
            gap: 20px;
            margin-top: 15px;
            flex-wrap: wrap;
        }
        .legend-item {
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .legend-dot {
            width: 16px;
            height: 16px;
            border-radius: 50%;
        }
        .legend-dot.blue { background: #5470c6; }
        .legend-dot.red { background: #ee0a24; }
        .legend-dot.green { background: #91cc75; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📍 曲径通室内导航平台</h1>
        <div id="chart"></div>
        <div class="info-panel">
            <h3>导航信息</h3>
            <div id="nav-info">加载中...</div>
            <div class="legend">
                <div class="legend-item">
                    <span class="legend-dot blue"></span>
                    <span>所有地点</span>
                </div>
                <div class="legend-item">
                    <span class="legend-dot green"></span>
                    <span>用户位置</span>
                </div>
                <div class="legend-item">
                    <span class="legend-dot red"></span>
                    <span>最近目标</span>
                </div>
            </div>
        </div>
    </div>

    <script type="text/javascript">
        var chart = echarts.init(document.getElementById('chart'));
        
        async function loadData() {
            try {
                const response = await fetch('/nearest?my_x=0&my_y=0');
                const data = await response.json();
                
                const nearest = data.nearest_location;
                const locationsResponse = await fetch('/locations');
                const locations = await locationsResponse.json();
                
                updateChart(locations, nearest, { x: 0, y: 0 });
                updateInfo(nearest);
            } catch (error) {
                console.error('加载数据失败:', error);
                document.getElementById('nav-info').innerHTML = '加载失败: ' + error.message;
            }
        }
        
        function updateChart(locations, nearest, userPos) {
            var allPoints = locations.map(loc => [loc.x, loc.y]);
            var nearestPoint = [nearest.x, nearest.y];
            var userPoint = [userPos.x, userPos.y];
            
            var option = {
                title: {
                    text: '室内地图导航',
                    left: 'center',
                    textStyle: {
                        fontSize: 18,
                        fontWeight: 'bold',
                        color: '#333'
                    }
                },
                tooltip: {
                    trigger: 'item',
                    formatter: function(params) {
                        if (params.seriesName === '用户位置') {
                            return `<strong>用户位置</strong><br/>坐标: (${params.value[0]}, ${params.value[1]})`;
                        } else if (params.seriesName === '最近目标') {
                            return `<strong>${nearest.name}</strong><br/>楼层: ${nearest.floor}<br/>类型: ${nearest.type}<br/>坐标: (${params.value[0]}, ${params.value[1]})<br/>距离: ${nearest.distance}`;
                        } else {
                            const loc = locations.find(l => l.x === params.value[0] && l.y === params.value[1]);
                            return `<strong>${loc ? loc.name : '未知'}</strong><br/>楼层: ${loc ? loc.floor : '未知'}<br/>类型: ${loc ? loc.type : '未知'}<br/>坐标: (${params.value[0]}, ${params.value[1]})`;
                        }
                    }
                },
                grid: {
                    left: '5%',
                    right: '5%',
                    bottom: '10%',
                    top: '15%',
                    containLabel: true
                },
                xAxis: {
                    type: 'value',
                    name: 'X 坐标',
                    nameLocation: 'middle',
                    nameGap: 30,
                    axisLabel: {
                        formatter: '{value}'
                    }
                },
                yAxis: {
                    type: 'value',
                    name: 'Y 坐标',
                    nameLocation: 'middle',
                    nameGap: 40,
                    axisLabel: {
                        formatter: '{value}'
                    }
                },
                series: [
                    {
                        name: '所有地点',
                        type: 'scatter',
                        data: allPoints,
                        symbolSize: 12,
                        itemStyle: {
                            color: '#5470c6',
                            borderWidth: 2,
                            borderColor: '#fff'
                        },
                        label: {
                            show: true,
                            formatter: function(params) {
                                const loc = locations.find(l => l.x === params.value[0] && l.y === params.value[1]);
                                return loc ? loc.name : '';
                            },
                            position: 'top',
                            fontSize: 12,
                            color: '#333'
                        }
                    },
                    {
                        name: '用户位置',
                        type: 'scatter',
                        data: [userPoint],
                        symbolSize: 25,
                        itemStyle: {
                            color: '#91cc75',
                            borderWidth: 3,
                            borderColor: '#fff',
                            shadowBlur: 10,
                            shadowColor: 'rgba(145, 204, 117, 0.5)'
                        },
                        label: {
                            show: true,
                            formatter: '用户',
                            position: 'bottom',
                            fontSize: 14,
                            fontWeight: 'bold',
                            color: '#91cc75'
                        }
                    },
                    {
                        name: '最近目标',
                        type: 'scatter',
                        data: [nearestPoint],
                        symbolSize: 35,
                        itemStyle: {
                            color: '#ee0a24',
                            borderWidth: 4,
                            borderColor: '#fff',
                            shadowBlur: 15,
                            shadowColor: 'rgba(238, 10, 36, 0.6)'
                        },
                        label: {
                            show: true,
                            formatter: nearest.name,
                            position: 'top',
                            fontSize: 14,
                            fontWeight: 'bold',
                            color: '#ee0a24'
                        }
                    },
                    {
                        name: '导航路径',
                        type: 'line',
                        data: [userPoint, nearestPoint],
                        lineStyle: {
                            type: 'dashed',
                            width: 3,
                            color: '#ee0a24',
                            opacity: 0.6
                        },
                        symbol: 'none'
                    }
                ]
            };
            
            chart.setOption(option);
        }
        
        function updateInfo(nearest) {
            const info = `
                <strong>最近目标:</strong> ${nearest.name}<br/>
                <strong>距离:</strong> ${nearest.distance} 单位<br/>
                <strong>楼层:</strong> ${nearest.floor} 层<br/>
                <strong>类型:</strong> ${nearest.type}<br/>
                <strong>坐标:</strong> (${nearest.x}, ${nearest.y})
            `;
            document.getElementById('nav-info').innerHTML = info;
        }
        
        window.onload = loadData;
        window.addEventListener('resize', function() {
            chart.resize();
        });
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)


# ============ 管理后台接口 ============

@app.get("/admin")
async def admin_page():
    """管理后台页面"""
    with open("templates/admin.html", "r", encoding="utf-8") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content)


# ==================== 管理后台 API ====================

@app.get("/admin/scenes")
async def get_scenes(db: AsyncSession = Depends(get_db)):
    """获取场景列表"""
    result = await db.execute(text("SELECT id, name, scene_type, default_start_name FROM scene ORDER BY id"))
    scenes = []
    for row in result.fetchall():
        scenes.append({
            "id": row.id,
            "name": row.name,
            "scene_type": row.scene_type,
            "default_start_name": row.default_start_name
        })
    return {"scenes": scenes}


@app.post("/admin/scene")
async def create_scene(request: Request, db: AsyncSession = Depends(get_db)):
    """创建新场景"""
    data = await request.json()
    async with db.begin():
        await db.execute(
            text("INSERT INTO scene (name, scene_type, default_start_name) VALUES (:name, :scene_type, :default_start_name)"),
            {
                "name": data.get("name"),
                "scene_type": data.get("scene_type", "mall"),
                "default_start_name": data.get("default_start_name")
            }
        )
    return {"success": True, "message": "场景创建成功"}


@app.get("/admin/scene/{scene_id}/floors")
async def get_scene_floors(scene_id: int, db: AsyncSession = Depends(get_db)):
    """获取场景下的楼层列表"""
    result = await db.execute(
        text("SELECT id, floor_name, map_image_url, is_active FROM floor WHERE scene_id = :scene_id ORDER BY floor_name"),
        {"scene_id": scene_id}
    )
    floors = []
    for row in result.fetchall():
        floors.append({
            "id": row.id,
            "floor_name": row.floor_name,
            "map_image_url": row.map_image_url,
            "is_active": row.is_active
        })
    return {"floors": floors}


@app.post("/admin/floor")
async def create_floor(
    scene_id: int = Query(...),
    floor_name: str = Query(...),
    db: AsyncSession = Depends(get_db)
):
    """创建楼层"""
    async with db.begin():
        await db.execute(
            text("INSERT INTO floor (scene_id, floor_name, is_active) VALUES (:scene_id, :floor_name, :is_active)"),
            {"scene_id": scene_id, "floor_name": floor_name, "is_active": True}
        )
    return {"success": True, "message": "楼层创建成功"}


@app.post("/admin/floor/{floor_id}/upload-map")
async def upload_floor_map(
    floor_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """上传楼层底图"""
    # 验证文件类型
    if not file.filename.lower().endswith(('.jpg', '.jpeg', '.png')):
        return {"success": False, "message": "只支持 JPG/PNG 格式"}
    
    # 生成唯一文件名
    file_ext = os.path.splitext(file.filename)[1]
    new_filename = f"floor_{floor_id}_{uuid.uuid4().hex}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, new_filename)
    
    # 保存文件
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)
    
    # 更新数据库
    image_url = f"/uploads/{new_filename}"
    async with db.begin():
        await db.execute(
            text("UPDATE floor SET map_image_url = :map_image_url, is_active = true WHERE id = :floor_id"),
            {"map_image_url": image_url, "floor_id": floor_id}
        )
    
    return {"success": True, "message": "底图上传成功", "image_url": image_url}


@app.get("/admin/floor/{floor_id}/pois")
async def get_floor_pois_admin(floor_id: int, db: AsyncSession = Depends(get_db)):
    """获取楼层的POI列表（管理后台）"""
    result = await db.execute(
        text("""
            SELECT id, name, aliases, category, floor_id, x_coord, y_coord, 
                   description, text_guide
            FROM poi 
            WHERE floor_id = :floor_id 
            ORDER BY id
        """),
        {"floor_id": floor_id}
    )
    pois = []
    for row in result.fetchall():
        pois.append({
            "id": row.id,
            "name": row.name,
            "aliases": row.aliases,
            "category": row.category,
            "floor_id": row.floor_id,
            "x_coord": row.x_coord,
            "y_coord": row.y_coord,
            "description": row.description,
            "text_guide": row.text_guide
        })
    return {"pois": pois}


@app.post("/admin/poi")
async def create_poi(request: Request, db: AsyncSession = Depends(get_db)):
    """创建POI"""
    data = await request.json()
    
    async with db.begin():
        await db.execute(
            text("""
                INSERT INTO poi (floor_id, name, aliases, category, x_coord, y_coord, 
                                 description, text_guide)
                VALUES (:floor_id, :name, :aliases, :category, :x_coord, :y_coord, 
                        :description, :text_guide)
            """),
            {
                "floor_id": data.get("floor_id"),
                "name": data.get("name"),
                "aliases": data.get("aliases", ""),
                "category": data.get("category", "other"),
                "x_coord": data.get("x_coord"),
                "y_coord": data.get("y_coord"),
                "description": data.get("description", ""),
                "text_guide": data.get("text_guide", "")
            }
        )
    return {"success": True, "message": "POI创建成功"}


@app.put("/admin/poi/{poi_id}")
async def update_poi(poi_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    """更新POI"""
    data = await request.json()
    
    async with db.begin():
        await db.execute(
            text("""
                UPDATE poi 
                SET name = :name, aliases = :aliases, category = :category, 
                    x_coord = :x_coord, y_coord = :y_coord, 
                    description = :description, text_guide = :text_guide
                WHERE id = :poi_id
            """),
            {
                "poi_id": poi_id,
                "name": data.get("name"),
                "aliases": data.get("aliases", ""),
                "category": data.get("category", "other"),
                "x_coord": data.get("x_coord"),
                "y_coord": data.get("y_coord"),
                "description": data.get("description", ""),
                "text_guide": data.get("text_guide", "")
            }
        )
    return {"success": True, "message": "POI更新成功"}


@app.delete("/admin/poi/{poi_id}")
async def delete_poi(poi_id: int, db: AsyncSession = Depends(get_db)):
    """删除POI"""
    async with db.begin():
        await db.execute(
            text("DELETE FROM poi WHERE id = :poi_id"),
            {"poi_id": poi_id}
        )
    return {"success": True, "message": "POI删除成功"}


# ===== 场景编辑删除 =====
@app.put("/admin/scene/{scene_id}")
async def update_scene(scene_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    """更新场景"""
    data = await request.json()
    async with db.begin():
        await db.execute(
            text("UPDATE scene SET name = :name, scene_type = :scene_type WHERE id = :scene_id"),
            {"scene_id": scene_id, "name": data.get("name"), "scene_type": data.get("scene_type", "mall")}
        )
    return {"success": True, "message": "场景更新成功"}


@app.delete("/admin/scene/{scene_id}")
async def delete_scene(scene_id: int, db: AsyncSession = Depends(get_db)):
    """删除场景及其所有楼层和POI"""
    async with db.begin():
        # 先删除该场景下所有楼层的POI
        await db.execute(
            text("DELETE FROM poi WHERE floor_id IN (SELECT id FROM floor WHERE scene_id = :scene_id)"),
            {"scene_id": scene_id}
        )
        # 删除该场景下所有楼层
        await db.execute(
            text("DELETE FROM floor WHERE scene_id = :scene_id"),
            {"scene_id": scene_id}
        )
        # 删除场景
        await db.execute(
            text("DELETE FROM scene WHERE id = :scene_id"),
            {"scene_id": scene_id}
        )
    return {"success": True, "message": "场景删除成功"}


# ===== 楼层编辑删除 =====
@app.put("/admin/floor/{floor_id}")
async def update_floor(floor_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    """更新楼层"""
    data = await request.json()
    async with db.begin():
        await db.execute(
            text("UPDATE floor SET floor_name = :floor_name WHERE id = :floor_id"),
            {"floor_id": floor_id, "floor_name": data.get("floor_name")}
        )
    return {"success": True, "message": "楼层更新成功"}


@app.delete("/admin/floor/{floor_id}")
async def delete_floor(floor_id: int, db: AsyncSession = Depends(get_db)):
    """删除楼层及其所有POI"""
    async with db.begin():
        # 先删除该楼层的所有POI
        await db.execute(
            text("DELETE FROM poi WHERE floor_id = :floor_id"),
            {"floor_id": floor_id}
        )
        # 删除楼层
        await db.execute(
            text("DELETE FROM floor WHERE id = :floor_id"),
            {"floor_id": floor_id}
        )
    return {"success": True, "message": "楼层删除成功"}


# ==================== 旧版兼容接口 ====================

@app.get("/admin/places")
async def get_all_places():
    """获取所有地点（旧版）"""
    async with async_session() as session:
        result = await session.execute(
            text("SELECT id, name, aliases, floor, x, y, type FROM locations ORDER BY floor, id")
        )
        places = []
        for row in result.fetchall():
            places.append({
                "id": row.id,
                "name": row.name,
                "aliases": row.aliases or "",
                "floor": row.floor,
                "x": row.x,
                "y": row.y,
                "type": row.type
            })
        return places


@app.post("/admin/add-place")
async def add_place(request: Request):
    """添加新地点（旧版）"""
    data = await request.json()
    
    async with async_session() as session:
        await session.execute(
            text("""
                INSERT INTO locations (name, aliases, type, floor, x, y) 
                VALUES (:name, :aliases, :type, :floor, :x, :y)
            """),
            {
                "name": data.get("name"),
                "aliases": data.get("aliases", ""),
                "type": data.get("type"),
                "floor": data.get("floor"),
                "x": data.get("x"),
                "y": data.get("y")
            }
        )
        await session.commit()
    return {"success": True, "message": "地点添加成功"}


@app.delete("/admin/place/{place_id}")
async def delete_place(place_id: int):
    """删除指定地点（旧版）"""
    async with async_session() as session:
        await session.execute(
            text("DELETE FROM locations WHERE id = :id"),
            {"id": place_id}
        )
        await session.commit()
    return {"success": True, "message": "地点删除成功"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8003, reload=True)
