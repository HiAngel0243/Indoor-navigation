import asyncpg


DATABASE_CONFIG = {
    "user": "postgres",
    "password": "1007596574",
    "host": "82.157.103.243",
    "port": 5432,
    "database": "postgres"
}


async def test_connection():
    try:
        conn = await asyncpg.connect(**DATABASE_CONFIG)
        await conn.close()
        print("🎉 数据库连接成功！")
    except Exception as e:
        print(f"数据库连接失败: {e}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_connection())
