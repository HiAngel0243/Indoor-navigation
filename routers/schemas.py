from pydantic import BaseModel
from typing import List, Optional


# ==================== 响应模型 ====================

class FloorResponse(BaseModel):
    """楼层响应模型"""
    id: int
    floor_name: str
    map_image_url: Optional[str]
    is_active: bool
    
    class Config:
        from_attributes = True


class SceneResponse(BaseModel):
    """场景响应模型"""
    id: int
    name: str
    scene_type: str
    default_start_name: Optional[str]
    floors: List[FloorResponse]
    
    class Config:
        from_attributes = True


class POIResponse(BaseModel):
    """POI响应模型（用于楼层POI列表）"""
    id: int
    name: str
    category: Optional[str]
    floor_id: int
    x_coord: float
    y_coord: float
    
    class Config:
        from_attributes = True


class POISearchResponse(BaseModel):
    """POI搜索响应模型（包含楼层信息和导航话术）"""
    id: int
    name: str
    aliases: Optional[str]
    category: Optional[str]
    floor_id: int
    floor_name: str  # 所属楼层名称
    x_coord: float
    y_coord: float
    description: Optional[str]
    text_guide: Optional[str]
    
    class Config:
        from_attributes = True


# ==================== 错误响应模型 ====================

class ErrorResponse(BaseModel):
    """错误响应模型"""
    code: int
    message: str
    detail: Optional[str] = None
