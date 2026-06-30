import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from models import Base, Scene, Floor, POI
from db import DATABASE_CONFIG

# 创建引擎
DATABASE_URL = f"postgresql+asyncpg://{DATABASE_CONFIG['user']}:{DATABASE_CONFIG['password']}@{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}"
engine = create_async_engine(DATABASE_URL)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_test_data():
    async with engine.begin() as conn:
        # 创建所有表
        await conn.run_sync(Base.metadata.create_all)
    
    async with async_session() as session:
        # 添加测试场景
        scene = Scene(
            name="万达广场店",
            scene_type="mall",
            default_start_name="1号门入口处"
        )
        session.add(scene)
        await session.commit()
        await session.refresh(scene)
        
        # 添加测试楼层
        floors = [
            Floor(scene_id=scene.id, floor_name="1F", map_image_url="images/floor1.png", is_active=True),
            Floor(scene_id=scene.id, floor_name="2F", map_image_url="images/floor2.png", is_active=True),
            Floor(scene_id=scene.id, floor_name="B1", map_image_url="images/floorB1.png", is_active=True)
        ]
        session.add_all(floors)
        await session.commit()
        
        # 获取楼层ID
        await session.refresh(floors[0])
        await session.refresh(floors[1])
        await session.refresh(floors[2])
        
        # 添加测试POI
        pois = [
            POI(floor_id=floors[0].id, name="星巴克", aliases="咖啡,Starbucks", category="餐饮", x_coord=20, y_coord=30, description="营业时间: 08:00-22:00", text_guide="进门左转直行50米"),
            POI(floor_id=floors[0].id, name="麦当劳", aliases="金拱门,McDonald's", category="餐饮", x_coord=50, y_coord=50, description="营业时间: 07:00-23:00", text_guide="中庭右侧"),
            POI(floor_id=floors[0].id, name="洗手间", aliases="厕所,卫生间,W.C.", category="厕所", x_coord=80, y_coord=20, description="公共卫生间", text_guide="靠近电梯口"),
            POI(floor_id=floors[0].id, name="1号电梯", aliases="电梯A,主电梯", category="电梯", x_coord=30, y_coord=70, description="直达各楼层", text_guide="位于商场中央"),
            POI(floor_id=floors[1].id, name="电影院", aliases="万达影城,IMAX", category="娱乐", x_coord=60, y_coord=40, description="营业时间: 10:00-24:00", text_guide="2楼东侧"),
            POI(floor_id=floors[1].id, name="优衣库", aliases="UNIQLO", category="服装", x_coord=40, y_coord=60, description="休闲服饰", text_guide="2楼西侧"),
            POI(floor_id=floors[1].id, name="ATM机", aliases="自动取款机", category="atm", x_coord=70, y_coord=80, description="24小时服务", text_guide="靠近扶梯"),
            POI(floor_id=floors[0].id, name="1号门入口", aliases="主入口,大门", category="entrance", x_coord=10, y_coord=10, description="商场主入口", text_guide="正大门")
        ]
        session.add_all(pois)
        await session.commit()
        
        print("测试数据初始化完成！")
        print(f"场景ID: {scene.id}")
        print(f"楼层数量: {len(floors)}")
        print(f"POI数量: {len(pois)}")

if __name__ == "__main__":
    asyncio.run(init_test_data())