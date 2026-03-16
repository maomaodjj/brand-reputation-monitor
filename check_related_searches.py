#!/usr/bin/env python3
"""
手动检查相关搜索词
使用requests获取百度搜索页面的相关搜索
"""
import requests
from bs4 import BeautifulSoup
import urllib.parse
import json
import re
from datetime import datetime

# 检查相关搜索的函数
def check_related_searches(keyword):
    """检查百度相关搜索"""
    search_url = f"https://www.baidu.com/s?wd={urllib.parse.quote(keyword)}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9',
    }
    
    try:
        response = requests.get(search_url, headers=headers, timeout=15)
        response.encoding = 'utf-8'
        
        if response.status_code != 200:
            print(f"❌ 搜索失败: {keyword}")
            return []
        
        # 尝试多种方法提取相关搜索
        related_searches = []
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 方法1: 查找包含"相关搜索"的区域
        for div in soup.find_all('div'):
            div_text = div.get_text(strip=True)
            if '相关搜索' in div_text or '相关' in div_text:
                links = div.find_all('a')
                for link in links:
                    text = link.get_text(strip=True)
                    if text and len(text) > 2 and len(text) < 50:
                        # 过滤掉明显不是相关搜索的链接
                        if not any(x in text for x in ['百度', '知道', '贴吧', '百科', '图片', '视频', '地图', '更多']):
                            related_searches.append(text)
        
        # 方法2: 查找特定的div class
        for class_pattern in ['rs', 'related', 'suggestion', 'c-row']:
            divs = soup.find_all(class_=lambda x: x and class_pattern in str(x))
            for div in divs:
                links = div.find_all('a')
                for link in links:
                    text = link.get_text(strip=True)
                    if text and text not in related_searches:
                        related_searches.append(text)
        
        # 去重并限制数量
        unique_searches = list(dict.fromkeys(related_searches))[:20]
        
        return unique_searches
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        return []

def analyze_negative_in_related(keywords):
    """分析相关搜索中的负面内容"""
    
    # 下拉词/相关搜索负面词库
    SUGGESTION_NEGATIVE_KEYWORDS = [
        "坑骗", "骗人", "被国家取消", "被取缔", "被查处", "被吊销", "被立案", "被调查", 
        "非法集资", "传销骗局", "陷阱", "圈套", "骗局", "投诉", "举报", "维权", "曝光", 
        "黑幕", "跑路", "不靠谱", "可靠吗", "可信吗", "靠谱吗", "是真的吗", "怎么样", "评价"
    ]
    
    print("=" * 70)
    print("相关搜索负面词检查")
    print("=" * 70)
    print()
    
    all_negatives = []
    
    for keyword in keywords:
        print(f"检查: {keyword}")
        print("-" * 70)
        
        related_searches = check_related_searches(keyword)
        
        if not related_searches:
            print("  未找到相关搜索")
            print()
            continue
        
        print(f"  找到 {len(related_searches)} 条相关搜索")
        
        # 检查负面词
        negatives = []
        for search_text in related_searches:
            text_lower = search_text.lower()
            found_words = []
            
            for negative_word in SUGGESTION_NEGATIVE_KEYWORDS:
                if negative_word in text_lower:
                    found_words.append(negative_word)
            
            if found_words:
                negatives.append({
                    "text": search_text,
                    "words": found_words
                })
        
        if negatives:
            print(f"  ⚠️  发现 {len(negatives)} 条负面相关搜索:")
            for item in negatives:
                words_str = ", ".join(item['words'])
                print(f"    - {item['text']}")
                print(f"      负面词: {words_str}")
                all_negatives.append({
                    "keyword": keyword,
                    "related_search": item['text'],
                    "negative_words": item['words']
                })
        else:
            print("  ✅ 未发现负面相关搜索")
        
        print()
    
    # 总结
    print("=" * 70)
    print("总结")
    print("=" * 70)
    print(f"总共发现 {len(all_negatives)} 条负面相关搜索")
    print()
    
    if all_negatives:
        print("详细列表:")
        for i, item in enumerate(all_negatives, 1):
            print(f"{i}. [{item['keyword']}] {item['related_search']}")
            print(f"   负面词: {', '.join(item['negative_words'])}")
    else:
        print("✅ 未发现负面相关搜索")
    
    return all_negatives

if __name__ == "__main__":
    keywords = ["盈米", "盈米基金", "且慢", "盈米启明星"]
    
    print()
    print("正在检查相关搜索中的负面内容...")
    print("这可能需要几秒钟...")
    print()
    
    results = analyze_negative_in_related(keywords)
    
    # 保存结果
    if results:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"/tmp/related_search_negatives_{timestamp}.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print()
        print(f"结果已保存到: {output_file}")

from datetime import datetime
