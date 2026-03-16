import requests
import urllib.parse
import re

def extract_related_searches_regex(html_content):
    """使用正则表达式提取相关搜索"""
    related_searches = []
    
    # 方法1: 查找包含"相关搜索"的文本
    pattern1 = r'相关搜索.*?<(?:div|span)[^>]*>([^<]+)<'
    matches1 = re.findall(pattern1, html_content, re.DOTALL | re.IGNORECASE)
    
    # 方法2: 查找百度特定的相关搜索格式
    pattern2 = r'rs["\']?\s*:\s*\[([^\]]+)\]'
    matches2 = re.findall(pattern2, html_content)
    
    # 方法3: 查找链接文本
    pattern3 = r'<a[^>]*>([^<]{3,50})</a>'
    matches3 = re.findall(pattern3, html_content)
    
    # 方法4: 查找JSON格式
    pattern4 = r'"s"\s*:\s*\[([^\]]+)\]'
    matches4 = re.findall(pattern4, html_content)
    
    # 组合结果
    all_texts = []
    all_texts.extend(matches1)
    for match in matches2:
        # 解析JSON数组
        try:
            import json
            data = json.loads(f'[{match}]')
            all_texts.extend(data)
        except:
            pass
    for match in matches4:
        try:
            import json
            data = json.loads(f'[{match}]')
            all_texts.extend(data)
        except:
            pass
    
    all_texts.extend(matches3)
    
    # 过滤和去重
    seen = set()
    unique_searches = []
    
    for text in all_texts:
        text = text.strip()
        # 过滤
        if not text or len(text) < 3 or len(text) > 100:
            continue
        if any(x in text for x in ['百度', '一下', '更多', '收起', '登录', '注册', '分享']):
            continue
        if text in seen:
            continue
        if not re.search(r'[\u4e00-\u9fff]', text):
            continue  # 至少包含一个中文字符
        
        seen.add(text)
        unique_searches.append(text)
        if len(unique_searches) >= 20:
            break
    
    return unique_searches

# 测试
keyword = "盈米启明星"
search_url = f"https://www.baidu.com/s?wd={urllib.parse.quote(keyword)}"

headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
}

response = requests.get(search_url, headers=headers)
related = extract_related_searches_regex(response.text)

print(f"找到 {len(related)} 条相关搜索:")
for i, item in enumerate(related, 1):
    print(f"  {i}. {item}")
