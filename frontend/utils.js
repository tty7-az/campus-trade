// frontend/utils.js

/**
 * 时间格式化工具函数
 * 自动处理 UTC+8 时区转换
 */

// 格式化日期时间
function formatDateTime(dateString) {
    if (!dateString) return '未知';
    
    const date = new Date(dateString);
    
    // 检查是否是有效日期
    if (isNaN(date.getTime())) return dateString;
    
    // 自动加8小时（修正 UTC 时差）
    const localDate = new Date(date.getTime() + 8 * 60 * 60 * 1000);
    
    // 格式化
    const year = localDate.getFullYear();
    const month = String(localDate.getMonth() + 1).padStart(2, '0');
    const day = String(localDate.getDate()).padStart(2, '0');
    const hours = String(localDate.getHours()).padStart(2, '0');
    const minutes = String(localDate.getMinutes()).padStart(2, '0');
    const seconds = String(localDate.getSeconds()).padStart(2, '0');
    
    return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`;
}

// 格式化日期
function formatDate(dateString) {
    if (!dateString) return '未知';
    
    const date = new Date(dateString);
    
    if (isNaN(date.getTime())) return dateString;
    
    // 自动加8小时
    const localDate = new Date(date.getTime() + 8 * 60 * 60 * 1000);
    
    const year = localDate. getFullYear();
    const month = String(localDate.getMonth() + 1).padStart(2, '0');
    const day = String(localDate.getDate()).padStart(2, '0');
    
    return `${year}-${month}-${day}`;
}

// 相对时间
function formatRelativeTime(dateString) {
    if (!dateString) return '未知';
    
    const date = new Date(dateString);
    const localDate = new Date(date.getTime() + 8 * 60 * 60 * 1000);
    const now = new Date();
    const diff = now - localDate;
    
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);
    
    if (days > 0) return `${days}天前`;
    if (hours > 0) return `${hours}小时前`;
    if (minutes > 0) return `${minutes}分钟前`;
    if (seconds > 0) return `${seconds}秒前`;
    return '刚刚';
}

// 格式化价格
function formatPrice(price) {
    if (price === null || price === undefined) return '¥0.00';
    return `¥${parseFloat(price).toFixed(2)}`;
}

// 格式化状态文本
function formatStatus(status) {
    const statusMap = {
        'available': '在售',
        'sold': '已售',
        'hidden': '已下架',
        'pending':  '待处理',
        'completed': '已完成',
        'cancelled': '已取消'
    };
    return statusMap[status] || status;
}