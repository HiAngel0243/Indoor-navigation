from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, func
from typing import List

from models import Scene, Floor, POI
from database import get_db
from .schemas import SceneResponse, POIResponse, POISearchResponse, ErrorResponse

router = APIRouter(prefix="/api", tags=["室内导航 API"])


@router.get("/scenes/{scene_id}", response_model=SceneResponse, responses={404: {"model": ErrorResponse}})
async def get_scene_and_floors(scene_id: int, db: AsyncSession = Depends(get_db)):
    """
    获取场景及楼层信息
    
    前端扫码进入时，通过传入的 scene_id，获取该场景的基本信息，以及该场景下所有已启用的楼层列表。
    
    :param scene_id: 场景ID
    :param db: 数据库会话
    :return: 场景信息及楼层列表
    """
    # 查询场景
    result = await db.execute(select(Scene).filter(Scene.id == scene_id))
    scene = result.scalar_one_or_none()
    
    if not scene:
        raise HTTPException(
            status_code=404,
            detail={"code": 404, "message": "场景不存在", "detail": f"未找到ID为 {scene_id} 的场景"}
        )
    
    # 查询该场景下所有已启用的楼层
    result = await db.execute(
        select(Floor).filter(Floor.scene_id == scene_id, Floor.is_active == True)
    )
    floors = result.scalars().all()
    
    # 组装响应数据
    return {
        "id": scene.id,
        "name": scene.name,
        "scene_type": scene.scene_type,
        "default_start_name": scene.default_start_name,
        "floors": [
            {
                "id": floor.id,
                "floor_name": floor.floor_name,
                "map_image_url": floor.map_image_url,
                "is_active": floor.is_active
            }
            for floor in floors
        ]
    }


@router.get("/floors/{floor_id}/pois", response_model=List[POIResponse], responses={404: {"model": ErrorResponse}})
async def get_floor_pois(floor_id: int, db: AsyncSession = Depends(get_db)):
    """
    获取指定楼层的POI列表
    
    前端切换到某个楼层时，拉取该楼层下所有的兴趣点（POI）。
    
    :param floor_id: 楼层ID
    :param db: 数据库会话
    :return: POI列表
    """
    # 先验证楼层是否存在
    result = await db.execute(select(Floor).filter(Floor.id == floor_id))
    floor = result.scalar_one_or_none()
    
    if not floor:
        raise HTTPException(
            status_code=404,
            detail={"code": 404, "message": "楼层不存在", "detail": f"未找到ID为 {floor_id} 的楼层"}
        )
    
    # 查询该楼层下的所有POI
    result = await db.execute(select(POI).filter(POI.floor_id == floor_id))
    pois = result.scalars().all()
    
    # 组装响应数据
    return [
        {
            "id": poi.id,
            "name": poi.name,
            "category": poi.category,
            "floor_id": poi.floor_id,
            "x_coord": poi.x_coord,
            "y_coord": poi.y_coord
        }
        for poi in pois
    ]


@router.get("/scenes/{scene_id}/search", response_model=List[POISearchResponse], responses={404: {"model": ErrorResponse}})
async def search_poi(
    scene_id: int,
    keyword: str = Query(..., description="搜索关键词"),
    db: AsyncSession = Depends(get_db)
):
    """
    综合搜索接口
    
    在指定场景下搜索POI，支持搜索名称、别名和类别。
    
    :param scene_id: 场景ID
    :param keyword: 搜索关键词
    :param db: 数据库会话
    :return: 匹配的POI列表
    """
    # 先验证场景是否存在
    result = await db.execute(select(Scene).filter(Scene.id == scene_id))
    scene = result.scalar_one_or_none()
    
    if not scene:
        raise HTTPException(
            status_code=404,
            detail={"code": 404, "message": "场景不存在", "detail": f"未找到ID为 {scene_id} 的场景"}
        )
    
    # 构建模糊搜索条件
    search_pattern = f"%{keyword}%"
    
    # 查询该场景下所有楼层的POI，进行模糊匹配
    result = await db.execute(
        select(POI, Floor.floor_name)
        .join(Floor, POI.floor_id == Floor.id)
        .filter(
            Floor.scene_id == scene_id,
            or_(
                POI.name.ilike(search_pattern),
                POI.aliases.ilike(search_pattern),
                POI.category.ilike(search_pattern)
            )
        )
    )
    
    # 处理查询结果
    results = []
    for poi, floor_name in result.all():
        results.append({
            "id": poi.id,
            "name": poi.name,
            "aliases": poi.aliases,
            "category": poi.category,
            "floor_id": poi.floor_id,
            "floor_name": floor_name,
            "x_coord": poi.x_coord,
            "y_coord": poi.y_coord,
            "description": poi.description,
            "text_guide": poi.text_guide
        })
    
    return results
