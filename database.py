from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from models import Base
from db import DATABASE_CONFIG

# ==================== 数据库配置 ====================
# 使用现有的 PostgreSQL 配置

# 构建连接字符串 (PostgreSQL 异步连接)
DATABASE_URL = f"postgresql+asyncpg://{DATABASE_CONFIG['user']}:{DATABASE_CONFIG['password']}@{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}"

# 创建异步引擎
async_engine = create_async_engine(
    DATABASE_URL,
    echo=True,              # 是否打印SQL语句
    pool_size=10,           # 连接池大小
    max_overflow=20,        # 最大溢出连接数
    pool_timeout=30,        # 连接超时时间
    pool_recycle=3600       # 连接回收时间（秒）
)

# 创建异步会话工厂
AsyncSessionLocal = sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# ==================== 初始化函数 ====================
async def init_db():
    """初始化数据库 - 创建所有表"""
    async with async_engine.begin() as conn:
        # 创建所有表（如果不存在）
        await conn.run_sync(Base.metadata.create_all)

# ==================== 依赖注入 ====================
async def get_db():
    """获取数据库会话（FastAPI依赖注入）"""
    async with AsyncSessionLocal() as session:
        yield session

# ==================== 配置说明 ====================
# 1. 当前使用 PostgreSQL + asyncpg
# 2. 如果需要切换到 MySQL，请安装 aiomysql 并修改 DATABASE_URL
#    DATABASE_URL = "mysql+aiomysql://user:password@host:port/dbname"
