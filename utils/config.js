// ===========================================
// 环境配置
// ===========================================

// 开发环境：本地开发时使用
const DEV_CONFIG = {
  API_BASE_URL: 'http://localhost:8003'
};

// 生产环境：部署上线时使用
const PROD_CONFIG = {
  API_BASE_URL: 'https://your-mall-nav.com'  // 修改为你的实际域名
};

// 根据环境自动选择配置
const ENV = 'dev';  // 开发环境设为 'dev'，生产环境设为 'prod'

const CONFIG = ENV === 'production' || ENV === 'prod' ? PROD_CONFIG : DEV_CONFIG;

// 导出 API 基础路径
module.exports = {
  API_BASE_URL: CONFIG.API_BASE_URL
};
