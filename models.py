from sqlalchemy import Column, Integer, String, Float, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Scene(Base):
    """场景/项目表 - 核心主表，区分不同客户"""
    __tablename__ = 'scene'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment='场景名称')
    scene_type = Column(String(50), nullable=False, comment='场景类型: mall/hospital/parking/office')
    default_start_name = Column(String(100), comment='扫码默认起点名称')
    created_at = Column(DateTime, default=datetime.now, comment='创建时间')
    
    # 关联关系
    floors = relationship('Floor', back_populates='scene', cascade='all, delete-orphan')
    ocr_records = relationship('OCRRecord', back_populates='scene', cascade='all, delete-orphan')


class Floor(Base):
    """楼层表 - 管理每个场景下的不同楼层底图"""
    __tablename__ = 'floor'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    scene_id = Column(Integer, ForeignKey('scene.id'), nullable=False, comment='关联场景ID')
    floor_name = Column(String(50), nullable=False, comment='楼层名称: 1F/B1/L3')
    map_image_url = Column(String(255), comment='底图图片路径')
    is_active = Column(Boolean, default=False, comment='是否启用')
    
    # 关联关系
    scene = relationship('Scene', back_populates='floors')
    pois = relationship('POI', back_populates='floor', cascade='all, delete-orphan')


class POI(Base):
    """POI兴趣点表 - 存储店铺、诊室、标志性地点"""
    __tablename__ = 'poi'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    floor_id = Column(Integer, ForeignKey('floor.id'), nullable=False, comment='关联楼层ID')
    name = Column(String(100), nullable=False, comment='标准名称')
    aliases = Column(String(255), comment='别名/俗称，逗号分隔')
    category = Column(String(50), comment='类别标签: 餐饮/厕所/电梯/心内科')
    x_coord = Column(Float, nullable=False, comment='底图X坐标')
    y_coord = Column(Float, nullable=False, comment='底图Y坐标')
    description = Column(Text, comment='详细描述')
    text_guide = Column(Text, comment='预配置文字导航话术')
    
    # 关联关系
    floor = relationship('Floor', back_populates='pois')


class OCRRecord(Base):
    """OCR识别记录表 - 记录客户上传照片和识别结果"""
    __tablename__ = 'ocr_record'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    scene_id = Column(Integer, ForeignKey('scene.id'), nullable=False, comment='关联场景ID')
    image_url = Column(String(255), comment='客户上传照片路径')
    extracted_text = Column(Text, comment='OCR提取的原始文字')
    status = Column(String(20), default='pending', comment='状态: pending/approved/rejected')
    
    # 关联关系
    scene = relationship('Scene', back_populates='ocr_records')
