#!/usr/bin/env python3
"""
品牌声誉监控系统 v2.1
监控百度搜索和微信搜一搜中的负面信息
新增：下拉词和相关搜索词专项监控（已优化相关搜索抓取）
"""

import requests
from bs4 import BeautifulSoup
import urllib.parse
from datetime import datetime
import json
import re
import os
import sys
import subprocess

# ==================== 配置 ====================

# 绕过系统代理（本机 MonoProxy 等工具会设置系统代理，若其转发异常会导致所有请求失败）
NO_PROXY = {'http': None, 'https': None}

# 监控关键词
MONITORED_KEYWORDS = ["盈米基金", "盈米", "且慢", "盈米启明星"]

# 报告保存目录
REPORT_DIR = os.path.expanduser("~/Desktop/品牌监控报告")

# 负面词汇库
NEGATIVE_KEYWORDS = {
    "高风险": ["骗局", "诈骗", "欺诈", "虚假", "坑人", "骗子", "传销", "非法", "跑路", "倒闭", "破产", "资金盘", "杀猪盘"],
    "中风险": ["投诉", "维权", "曝光", "黑幕", "内幕", "违规", "违法", "监管", "处罚", "丑闻", "纠纷"],
    "质疑类": ["靠谱吗", "可信吗", "是真的吗", "怎么样", "评价如何", "口碑", "避坑", "避雷", "别信", "慎入", "值得吗"],
    "问题类": ["风险", "危险", "警告", "差评", "烂", "垃圾", "骗人", "后悔", "被坑", "上当", "拉黑", "举报"],
    "服务问题": ["服务差", "不退款", "客服差", "态度差", "拖延", "推诿", "失联", "无法提现"],
    "产品问题": ["亏损", "暴跌", "套牢", "暴雷", "兑付危机", "违约"],
}

# 下拉词和相关搜索词专项词汇（更敏感）
SUGGESTION_NEGATIVE_KEYWORDS = [
    "坑骗", "骗人", "被国家取消", "被取缔", "被查处", "被吊销", "被立案", "被调查", "非法集资", "传销骗局",
    "陷阱", "圈套", "骗局", "投诉", "举报", "维权", "曝光", "黑幕", "跑路",
    "不靠谱", "可靠吗", "可信吗", "靠谱吗", "是真的吗", "怎么样", "评价"
]

# ==================== 工具函数 ====================

def analyze_sentiment(text):
    """分析文本情感"""
    if not text:
        return [], "无风险"

    found_negatives = []
    text_lower = text.lower()

    for category, keywords in NEGATIVE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text_lower:
                found_negatives.append({
                    "word": keyword,
                    "category": category
                })

    # 去重
    seen = set()
    unique_negatives = []
    for item in found_negatives:
        if item["word"] not in seen:
            seen.add(item["word"])
            unique_negatives.append(item)

    # 评估风险等级
    if len(unique_negatives) >= 5:
        risk_level = "高风险"
    elif len(unique_negatives) >= 2:
        risk_level = "中风险"
    elif len(unique_negatives) >= 1:
        risk_level = "低风险"
    else:
        risk_level = "无风险"

    return unique_negatives, risk_level

def analyze_suggestion_negative(text):
    """分析下拉词和相关搜索词的负面内容（更敏感）"""
    if not text:
        return [], "无风险"

    found_negatives = []
    text_lower = text.lower()

    for keyword in SUGGESTION_NEGATIVE_KEYWORDS:
        if keyword in text_lower:
            found_negatives.append({
                "word": keyword,
                "type": "下拉词/相关搜索负面"
            })

    # 去重
    seen = set()
    unique_negatives = []
    for item in found_negatives:
        if item["word"] not in seen:
            seen.add(item["word"])
            unique_negatives.append(item)

    # 下拉词相关搜索的风险评估（更严格）
    if len(unique_negatives) >= 3:
        risk_level = "高风险"
    elif len(unique_negatives) >= 1:
        risk_level = "中风险"
    else:
        risk_level = "无风险"

    return unique_negatives, risk_level

# ==================== 百度搜索 ====================

def get_baidu_suggestions(keyword):
    """获取百度搜索下拉词建议"""
    try:
        # 使用百度建议API
        suggest_url = f"https://suggestion.baidu.com/su?wd={urllib.parse.quote(keyword)}&cb=callback"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        
        response = requests.get(suggest_url, headers=headers, timeout=10, proxies=NO_PROXY)
        
        # 解析JSONP响应
        if response.status_code == 200:
            content = response.text
            # 提取JSON部分
            start = content.find('[')
            end = content.rfind(']') + 1
            if start > 0 and end > 0:
                json_str = content[start:end]
                data = json.loads(json_str)
                if len(data) > 1:
                    suggestions = data[1]
                    return suggestions
        
        return []
    except Exception as e:
        print(f"    ⚠️  下拉词获取失败: {e}")
        return []

def extract_related_searches_from_soup(soup):
    """从BeautifulSoup对象中提取相关搜索（改进版）"""
    related_searches = []
    
    # 尝试多种方法
    # 方法1: 查找包含"相关搜索"的区域
    for element in soup.find_all(['div', 'span', 'p']):
        text = element.get_text(strip=True)
        if '相关搜索' in text or '相关' in text:
            # 在这个元素中查找链接
            links = element.find_all('a', class_=True, href=True)
            for link in links:
                link_text = link.get_text(strip=True)
                link_class = ' '.join(link.get('class', []))
                link_href = link.get('href', '')
                
                # 过滤
                if (link_text and 
                    len(link_text) > 2 and 
                    len(link_text) < 100 and
                    not any(x in link_text for x in ['百度', '一下', '更多', '收起']) and
                    link_text not in related_searches):
                    related_searches.append(link_text)
    
    # 方法2: 查找特定class
    for class_pattern in ['rs', 'related', 'c-row', 'c-span']:
        elements = soup.find_all(class_=lambda x: x and any(pattern in ' '.join(x).lower() for pattern in [class_pattern]))
        for element in elements[:5]:  # 只检查前5个
            links = element.find_all('a')
            for link in links:
                text = link.get_text(strip=True)
                if text and text not in related_searches:
                    related_searches.append(text)
    
    # 去重并限制数量
    seen = set()
    unique_searches = []
    for item in related_searches[:30]:
        if item and item not in seen:
            seen.add(item)
            unique_searches.append(item)
    
    return unique_searches[:20]

def search_baidu(keyword):
    """搜索百度并提取结果"""
    search_url = f"https://www.baidu.com/s?wd={urllib.parse.quote(keyword)}&pn=0"

    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }

    try:
        print(f"  [百度] 正在搜索: {keyword}...")
        response = requests.get(search_url, headers=headers, timeout=15, proxies=NO_PROXY)
        response.encoding = 'utf-8'

        if response.status_code != 200:
            print(f"    ❌ HTTP状态码: {response.status_code}")
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
        results = []

        # 获取下拉词建议
        suggestions = get_baidu_suggestions(keyword)
        suggestion_negatives = []
        for suggestion in suggestions:
            negatives, risk = analyze_suggestion_negative(suggestion)
            if negatives:
                suggestion_negatives.append({
                    "text": suggestion,
                    "negatives": negatives,
                    "risk_level": risk
                })

        # 提取搜索结果
        result_divs = soup.find_all('div', class_=re.compile('result'))
        if not result_divs:
            content_div = soup.find('div', id='content')
            if content_div:
                result_divs = content_div.find_all('div', recursive=False)

        # 提取相关搜索（使用改进的方法）
        related_searches_raw = extract_related_searches_from_soup(soup)
        
        # 分析相关搜索中的负面内容
        related_searches = []
        for search_text in related_searches_raw:
            negatives, risk = analyze_suggestion_negative(search_text)
            related_searches.append({
                "text": search_text,
                "negatives": negatives,
                "risk_level": risk
            })

        suggestion_count = len(suggestion_negatives)
        related_negative_count = sum(1 for r in related_searches if r["negatives"])
        
        print(f"    找到 {len(result_divs)} 个结果容器, {suggestion_count} 个下拉词负面, {related_negative_count} 个相关搜索负面")

        for idx, div in enumerate(result_divs[:30], 1):
            try:
                # 提取标题
                title_elem = div.find('h3') or div.find('a', class_='t') or div.find('a')
                title = title_elem.get_text(strip=True) if title_elem else "未找到标题"

                # 提取摘要
                summary_elem = div.find('div', class_='c-abstract') or div.find('div', class_='c-span-last')
                if summary_elem:
                    summary = summary_elem.get_text(strip=True)
                else:
                    all_text = div.get_text(strip=True)
                    summary = all_text.replace(title, '', 1).strip()

                # 提取链接
                link_elem = div.find('a')
                link = link_elem.get('href', '') if link_elem else ''

                # 分析负面内容
                text_to_analyze = f"{title} {summary}"
                negatives, risk = analyze_sentiment(text_to_analyze)

                results.append({
                    "position": idx,
                    "title": title,
                    "summary": summary[:300] if summary else "",
                    "link": link[:150],
                    "negatives": negatives,
                    "risk_level": risk
                })

            except Exception:
                continue

        return {
            "platform": "百度",
            "keyword": keyword,
            "total_results": len(result_divs),
            "suggestions": suggestion_negatives,
            "negative_results": [r for r in results if r["negatives"]],
            "related_searches": related_searches
        }

    except Exception as e:
        print(f"    ❌ 搜索错误: {e}")
        return None

# ==================== 微信搜一搜 ====================

def search_wechat(keyword):
    """微信搜一搜（通过搜狗微信搜索）"""
    search_url = f"https://weixin.sogou.com/weixin?type=2&query={urllib.parse.quote(keyword)}&ie=utf8"

    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Referer': 'https://weixin.sogou.com/'
    }

    try:
        print(f"  [微信] 正在搜索: {keyword}...")
        response = requests.get(search_url, headers=headers, timeout=15, proxies=NO_PROXY)
        response.encoding = 'utf-8'

        if response.status_code != 200:
            print(f"    ❌ HTTP状态码: {response.status_code}")
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
        results = []

        news_boxes = soup.find_all('div', class_='news-box')
        news_lists = soup.find_all('div', class_='news-list')
        all_containers = news_boxes + news_lists

        if not all_containers:
            all_containers = soup.find_all('li', class_='news-box-item')

        print(f"    找到 {len(all_containers)} 个结果容器")

        for idx, container in enumerate(all_containers[:20], 1):
            try:
                title_elem = container.find('h3') or container.find('a', class_='account-title')
                title = title_elem.get_text(strip=True) if title_elem else "未找到标题"

                summary_elem = container.find('p', class_='txt-info') or container.find('p')
                summary = summary_elem.get_text(strip=True) if summary_elem else ""

                link_elem = container.find('a')
                link = link_elem.get('href', '') if link_elem else ''

                account_elem = container.find('a', class_='account')
                account = account_elem.get_text(strip=True) if account_elem else ""

                text_to_analyze = f"{title} {summary}"
                negatives, risk = analyze_sentiment(text_to_analyze)

                results.append({
                    "position": idx,
                    "title": title,
                    "summary": summary[:300] if summary else "",
                    "link": link[:150],
                    "account": account,
                    "negatives": negatives,
                    "risk_level": risk
                })

            except Exception:
                continue

        print(f"    成功解析 {len(results)} 条结果")

        return {
            "platform": "微信",
            "keyword": keyword,
            "total_results": len(all_containers),
            "negative_results": [r for r in results if r["negatives"]],
            "related_searches": []
        }

    except Exception as e:
        print(f"    ❌ 微信搜索错误: {e}")
        return None

# ==================== 报告生成 ====================

def generate_html_report(keywords, baidu_data, wechat_data):
    """生成HTML格式的品牌监控报告"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_str = datetime.now().strftime("%Y%m%d")

    # 读取CSS和JS文件
    script_dir = os.path.dirname(os.path.abspath(__file__))
    css_file = os.path.join(script_dir, "templates", "report_style.css")
    js_file = os.path.join(script_dir, "templates", "report_interactions.js")

    try:
        with open(css_file, 'r', encoding='utf-8') as f:
            css_content = f.read()
    except:
        css_content = ""  # 降级：使用内联样式

    try:
        with open(js_file, 'r', encoding='utf-8') as f:
            js_content = f.read()
    except:
        js_content = ""  # 降级：无交互

    # 辅助函数：HTML转义
    def escape_html(text):
        if not text:
            return ""
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        text = text.replace("'", '&#x27;')
        return text

    # 辅助函数：获取风险等级CSS类
    def get_risk_class(level):
        mapping = {
            "高风险": "risk-high",
            "中风险": "risk-medium",
            "低风险": "risk-low",
            "无风险": "risk-none"
        }
        return mapping.get(level, "")

    # 辅助函数：评估总体风险
    def assess_overall_risk(baidu_data, wechat_data):
        total_indicators = 0
        for keyword in keywords:
            if keyword in baidu_data:
                data = baidu_data[keyword]
                total_indicators += len(data["negative_results"])
                total_indicators += len(data.get("suggestions", []))
                total_indicators += sum(1 for r in data.get("related_searches", []) if r["negatives"])
            if keyword in wechat_data:
                total_indicators += len(wechat_data[keyword]["negative_results"])

        if total_indicators >= 5:
            return "高风险", "risk-high"
        elif total_indicators >= 2:
            return "中风险", "risk-medium"
        elif total_indicators >= 1:
            return "低风险", "risk-low"
        else:
            return "无风险", "risk-none"

    # 开始构建HTML
    html_parts = []

    # HTML头部
    html_parts.append('''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>品牌监控报告 - ''' + date_str + '''</title>
    <style>
''' + css_content + '''
    </style>
</head>
<body>
    <header>
        <h1>品牌监控报告</h1>
        <p style="color: #6c757d; margin-bottom: 30px;">
            <strong>生成时间:</strong> ''' + timestamp + ''' |
            <strong>监控平台:</strong> 百度搜索、微信搜一搜 |
            <strong>监控关键词:</strong> ''' + ', '.join(keywords) + '''
        </p>
    </header>

    <!-- 目录导航 -->
    <nav class="toc">
        <div class="toc-title">📋 目录导航</div>
        <div class="toc-list"></div>
    </nav>

    <main class="report-content">''')

    # 概览部分
    html_parts.append('''
        <section class="overview">
            <h2 id="section-overview">📊 负面信息概览</h2>
    ''')

    for keyword in keywords:
        if keyword in baidu_data:
            data = baidu_data[keyword]
            negative_count = len(data["negative_results"])
            suggestion_count = len(data.get("suggestions", []))
            related_negative_count = sum(1 for r in data.get("related_searches", []) if r["negatives"])

            total_negative_indicators = negative_count + suggestion_count + related_negative_count

            if total_negative_indicators >= 5:
                risk, risk_class = "高风险", "risk-high"
            elif total_negative_indicators >= 2:
                risk, risk_class = "中风险", "risk-medium"
            elif total_negative_indicators >= 1:
                risk, risk_class = "低风险", "risk-low"
            else:
                risk, risk_class = "无风险", "risk-none"

            html_parts.append(f'''
            <div class="brand-card">
                <h3>{escape_html(keyword)} (百度)</h3>
                <ul>
                    <li>负面搜索结果: <strong>{negative_count}</strong> 条</li>
                    <li>📉 下拉词负面: <strong>{suggestion_count}</strong> 条 ⚠️</li>
                    <li>🔍 相关搜索负面: <strong>{related_negative_count}</strong> 条 ⚠️</li>
                    <li>风险等级: <span class="{risk_class}">{risk}</span></li>
                </ul>
            </div>
            ''')

    html_parts.append('''
        </section>
    ''')

    # 百度详细分析
    html_parts.append('''
        <section class="baidu-details">
            <h2 id="section-baidu">百度搜索详细分析</h2>
    ''')

    for keyword in keywords:
        if keyword not in baidu_data:
            continue

        data = baidu_data[keyword]
        html_parts.append(f'''
        <details class="brand-section">
            <summary>{escape_html(keyword)}</summary>
        ''')

        # 下拉词负面分析
        if data.get("suggestions"):
            html_parts.append(f'''
            <h3>📉 下拉词负面分析 ({len(data['suggestions'])} 条)</h3>
            <p style="color: #6c757d; margin-bottom: 10px;">这是用户搜索时看到的联想词，直接影响品牌形象</p>
            ''')
            for item in data["suggestions"]:
                risk_class = get_risk_class(item["risk_level"])
                negatives_text = ', '.join([n['word'] for n in item['negatives']])
                html_parts.append(f'''
                <div class="negative-item">
                    <h4>{escape_html(item['text'])}</h4>
                    <ul>
                        <li>风险等级: <span class="{risk_class}">{escape_html(item['risk_level'])}</span></li>
                        <li>负面词: {escape_html(negatives_text)}</li>
                    </ul>
                </div>
                ''')
        else:
            html_parts.append('''
            <div class="no-risk">✅ 下拉词中未发现负面内容</div>
            ''')

        # 相关搜索负面分析
        negative_related = [r for r in data.get("related_searches", []) if r["negatives"]]
        if negative_related:
            html_parts.append(f'''
            <h3>🔍 相关搜索负面分析 ({len(negative_related)} 条)</h3>
            <p style="color: #6c757d; margin-bottom: 10px;">这些是百度推荐的相关搜索，会影响用户认知</p>
            ''')
            for item in negative_related[:10]:
                risk_class = get_risk_class(item["risk_level"])
                negatives_text = ', '.join([n['word'] for n in item['negatives']])
                html_parts.append(f'''
                <div class="negative-item">
                    <h4>{escape_html(item['text'])}</h4>
                    <ul>
                        <li>风险等级: <span class="{risk_class}">{escape_html(item['risk_level'])}</span></li>
                        <li>负面词: {escape_html(negatives_text)}</li>
                    </ul>
                </div>
                ''')

        # 负面搜索结果
        if data["negative_results"]:
            html_parts.append(f'''
            <h3>负面搜索结果 ({len(data['negative_results'])} 条)</h3>
            ''')
            for result in data["negative_results"][:15]:
                risk_class = get_risk_class(result["risk_level"])
                negatives_text = ', '.join([n['word'] for n in result['negatives']])
                html_parts.append(f'''
                <div class="negative-item">
                    <h4>#{result['position']}: {escape_html(result['title'])}</h4>
                    <ul>
                        <li>风险等级: <span class="{risk_class}">{escape_html(result['risk_level'])}</span></li>
                        <li>负面词汇: {escape_html(negatives_text)}</li>
                    </ul>
                    {f'<p><strong>摘要:</strong> {escape_html(result["summary"][:200])}...</p>' if result.get('summary') else ''}
                    {f'<p><a href="{escape_html(result["link"])}" target="_blank">查看链接 →</a></p>' if result.get('link') else ''}
                </div>
                ''')
        else:
            html_parts.append('''
            <div class="no-risk">✅ 未发现明显负面内容</div>
            ''')

        html_parts.append('''
        </details>
        ''')

    html_parts.append('''
        </section>
    ''')

    # 微信详细分析
    html_parts.append('''
        <section class="wechat-details">
            <h2 id="section-wechat">微信搜一搜详细分析</h2>
    ''')

    for keyword in keywords:
        if keyword not in wechat_data:
            continue

        data = wechat_data[keyword]
        html_parts.append(f'''
        <details class="brand-section">
            <summary>{escape_html(keyword)} (微信)</summary>
        ''')

        if data["negative_results"]:
            html_parts.append(f'''
            <h3>负面文章 ({len(data['negative_results'])} 条)</h3>
            ''')
            for result in data["negative_results"][:15]:
                risk_class = get_risk_class(result["risk_level"])
                negatives_text = ', '.join([n['word'] for n in result['negatives']])
                html_parts.append(f'''
                <div class="negative-item">
                    <h4>#{result['position']}: {escape_html(result['title'])}</h4>
                    <ul>
                        {f'<li><strong>公众号:</strong> {escape_html(result["account"])}</li>' if result.get('account') else ''}
                        <li>风险等级: <span class="{risk_class}">{escape_html(result['risk_level'])}</span></li>
                        <li>负面词汇: {escape_html(negatives_text)}</li>
                    </ul>
                    {f'<p><strong>摘要:</strong> {escape_html(result["summary"][:200])}...</p>' if result.get('summary') else ''}
                    {f'<p><a href="{escape_html(result["link"])}" target="_blank">查看链接 →</a></p>' if result.get('link') else ''}
                </div>
                ''')
        else:
            html_parts.append('''
            <div class="no-risk">✅ 未发现明显负面内容</div>
            ''')

        html_parts.append('''
        </details>
        ''')

    html_parts.append('''
        </section>
    ''')

    # 总体评估
    total_baidu = sum(len(d.get("negative_results", [])) for d in baidu_data.values())
    total_wechat = sum(len(d.get("negative_results", [])) for d in wechat_data.values())
    total_suggestions = sum(len(d.get("suggestions", [])) for d in baidu_data.values())
    total_related = sum(sum(1 for r in d.get("related_searches", []) if r["negatives"]) for d in baidu_data.values())

    overall_risk, overall_risk_class = assess_overall_risk(baidu_data, wechat_data)

    html_parts.append(f'''
        <section class="summary-section">
            <h2 id="section-summary">总体风险评估</h2>
            <p style="font-size: 1.1em; margin-bottom: 20px;">
                <strong>整体风险等级:</strong> <span class="{overall_risk_class}" style="font-size: 1.2em;">{overall_risk}</span>
            </p>
            <ul>
                <li>百度负面结果: <strong>{total_baidu}</strong> 条</li>
                <li>📉 下拉词负面: <strong>{total_suggestions}</strong> 条 ⚠️</li>
                <li>🔍 相关搜索负面: <strong>{total_related}</strong> 条 ⚠️</li>
                <li>微信负面文章: <strong>{total_wechat}</strong> 条</li>
                <li><strong>总计:</strong> <strong>{total_baidu + total_wechat}</strong> 条</li>
                <li><strong>下拉词+相关搜索:</strong> <strong>{total_suggestions + total_related}</strong> 条</li>
            </ul>
        </section>

        <div class="footer">
            <p>监控时间: {timestamp}</p>
            <p>监控范围: 百度搜索前3页、微信搜一搜前2页</p>
            <p>报告由品牌声誉监控系统自动生成 (v2.2)</p>
        </div>
    </main>

    <script>
''' + js_content + '''
    </script>
</body>
</html>''')

    return "\n".join(html_parts), date_str

def generate_report(keywords, baidu_data, wechat_data):
    """生成品牌监控报告"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    date_str = datetime.now().strftime("%Y%m%d")

    report_lines = [
        f"# 品牌声誉监控报告",
        f"",
        f"**生成时间**: {timestamp}",
        f"**监控平台**: 百度搜索、微信搜一搜",
        f"**监控关键词**: {', '.join(keywords)}",
        f"",
        f"---",
        f"",
        f"## 📊 负面信息概览",
        f"",
    ]

    all_stats = {
        "high": 0,
        "medium": 0,
        "low": 0,
        "no_risk": 0,
        "baidu_negatives": 0,
        "wechat_negatives": 0,
        "suggestion_negatives": 0,
        "related_negatives": 0,
    }

    # 统计百度数据
    for keyword in keywords:
        if keyword not in baidu_data:
            continue

        data = baidu_data[keyword]
        negative_count = len(data["negative_results"])
        suggestion_count = len(data.get("suggestions", []))
        related_negative_count = sum(1 for r in data["related_searches"] if r["negatives"])
        
        all_stats["baidu_negatives"] += negative_count
        all_stats["suggestion_negatives"] += suggestion_count
        all_stats["related_negatives"] += related_negative_count

        # 风险评估（考虑下拉词和相关搜索）
        total_negative_indicators = negative_count + suggestion_count + related_negative_count
        
        if total_negative_indicators >= 5:
            all_stats["high"] += 1
            risk = "高风险"
        elif total_negative_indicators >= 2:
            all_stats["medium"] += 1
            risk = "中风险"
        elif total_negative_indicators >= 1:
            all_stats["low"] += 1
            risk = "低风险"
        else:
            all_stats["no_risk"] += 1
            risk = "无风险"

        report_lines.extend([
            f"### {keyword} (百度)",
            f"",
            f"- 负面搜索结果: **{negative_count}** 条",
            f"- 📉 下拉词负面: **{suggestion_count}** 条 ⚠️",
            f"- 🔍 相关搜索负面: **{related_negative_count}** 条 ⚠️",
            f"- **风险等级**: {risk}",
            f"",
        ])

    # 统计微信数据
    for keyword in keywords:
        if keyword not in wechat_data:
            continue

        data = wechat_data[keyword]
        negative_count = len(data["negative_results"])
        all_stats["wechat_negatives"] += negative_count

        if negative_count >= 5:
            risk = "高风险"
        elif negative_count >= 2:
            risk = "中风险"
        elif negative_count >= 1:
            risk = "低风险"
        else:
            risk = "无风险"

        report_lines.extend([
            f"### {keyword} (微信)",
            f"",
            f"- 负面文章: **{negative_count}** 条",
            f"- **风险等级**: {risk}",
            f"",
        ])

    report_lines.extend(["---", ""])

    # 百度详细结果
    report_lines.append("## 百度搜索详细分析")
    report_lines.append("")

    for keyword in keywords:
        if keyword not in baidu_data:
            continue

        data = baidu_data[keyword]
        report_lines.append(f"### {keyword}")
        report_lines.append("")

        # 📉 下拉词负面分析
        if data.get("suggestions"):
            report_lines.append(f"#### 📉 下拉词负面分析 ({len(data['suggestions'])} 条)")
            report_lines.append("")
            report_lines.append("**这是用户搜索时看到的联想词，直接影响品牌形象**")
            report_lines.append("")

            for item in data["suggestions"]:
                report_lines.append(f"- **{item['text']}**")
                report_lines.append(f"  - 风险等级: {item['risk_level']}")
                report_lines.append(f"  - 负面词: {', '.join([n['word'] for n in item['negatives']])}")
                report_lines.append("")

            if not data["suggestions"]:
                report_lines.append("✅ 下拉词中未发现负面内容")
                report_lines.append("")
        else:
            report_lines.append("#### 📉 下拉词负面分析")
            report_lines.append("")
            report_lines.append("✅ 下拉词中未发现负面内容")
            report_lines.append("")

        # 🔍 相关搜索负面分析
        negative_related = [r for r in data["related_searches"] if r["negatives"]]
        if negative_related:
            report_lines.append(f"#### 🔍 相关搜索负面分析 ({len(negative_related)} 条)")
            report_lines.append("")
            report_lines.append("**这些是百度推荐的相关搜索，会影响用户认知**")
            report_lines.append("")

            for item in negative_related[:10]:
                report_lines.append(f"- **{item['text']}** (风险: {item['risk_level']})")
                report_lines.append(f"  - 负面词: {', '.join([n['word'] for n in item['negatives']])}")
                report_lines.append("")

            if not data.get("suggestions") and not negative_related:
                report_lines.append("✅ 相关搜索中未发现负面内容")
                report_lines.append("")
        else:
            if data["related_searches"]:
                report_lines.append("#### 🔍 相关搜索负面分析")
                report_lines.append("")
                report_lines.append("✅ 相关搜索中未发现负面内容")
                report_lines.append("")

        # 负面搜索结果
        if data["negative_results"]:
            report_lines.append(f"#### 负面搜索结果 ({len(data['negative_results'])} 条)")
            report_lines.append("")

            for result in data["negative_results"][:15]:
                report_lines.append(f"##### #{result['position']}: {result['title']}")
                report_lines.append(f"- **风险等级**: {result['risk_level']}")
                report_lines.append(f"- **负面词汇**: {', '.join([n['word'] for n in result['negatives']])}")
                if result['summary']:
                    report_lines.append(f"- **摘要**: {result['summary'][:200]}...")
                if result['link']:
                    report_lines.append(f"- **链接**: {result['link']}")
                report_lines.append("")
        else:
            report_lines.append("#### 负面搜索结果")
            report_lines.append("")
            report_lines.append("✅ 未发现明显负面内容")
            report_lines.append("")

        report_lines.append("---")
        report_lines.append("")

    # 微信详细结果
    report_lines.append("## 微信搜一搜详细分析")
    report_lines.append("")

    for keyword in keywords:
        if keyword not in wechat_data:
            continue

        data = wechat_data[keyword]
        report_lines.append(f"### {keyword}")
        report_lines.append("")

        if data["negative_results"]:
            report_lines.append(f"#### 负面文章 ({len(data['negative_results'])} 条)")
            report_lines.append("")

            for result in data["negative_results"][:15]:
                report_lines.append(f"##### #{result['position']}: {result['title']}")
                if result['account']:
                    report_lines.append(f"- **公众号**: {result['account']}")
                report_lines.append(f"- **风险等级**: {result['risk_level']}")
                report_lines.append(f"- **负面词汇**: {', '.join([n['word'] for n in result['negatives']])}")
                if result['summary']:
                    report_lines.append(f"- **摘要**: {result['summary'][:200]}...")
                if result['link']:
                    report_lines.append(f"- **链接**: {result['link']}")
                report_lines.append("")
        else:
            report_lines.append("✅ 未发现明显负面内容")
            report_lines.append("")

        report_lines.append("---")
        report_lines.append("")

    # 总体评估和建议
    total_negatives = all_stats["baidu_negatives"] + all_stats["wechat_negatives"]
    total_suggestion_related = all_stats["suggestion_negatives"] + all_stats["related_negatives"]

    report_lines.extend([
        f"## 总体风险评估",
        f"",
        f"- 百度负面结果: **{all_stats['baidu_negatives']}** 条",
        f"- 📉 下拉词负面: **{all_stats['suggestion_negatives']}** 条 ⚠️",
        f"- 🔍 相关搜索负面: **{all_stats['related_negatives']}** 条 ⚠️",
        f"- 微信负面文章: **{all_stats['wechat_negatives']}** 条",
        f"- **总计**: **{total_negatives}** 条",
        f"- **下拉词+相关搜索**: **{total_suggestion_related}** 条",
        f"",
        f"### 建议措施",
        f"",
    ])

    if all_stats['high'] > 0 or total_suggestion_related >= 5:
        report_lines.extend([
            "⚠️ **紧急建议**:",
            "",
            f"发现 {total_suggestion_related} 条下拉词/相关搜索负面，需要重点关注：",
            "1. 立即审查所有高风险负面内容",
            "2. 下拉词和相关搜索直接影响用户第一印象",
            "3. 考虑通过SEO优化改善搜索联想词",
            "4. 准备公关应对方案和正面内容推广",
            "5. 加强正面内容建设和品牌形象维护",
            "",
        ])
    elif all_stats['medium'] > 0 or all_stats['low'] > 0 or total_suggestion_related > 0:
        report_lines.extend([
            "⚡ **建议措施**:",
            "",
            f"发现 {total_suggestion_related} 条下拉词/相关搜索负面，建议：",
            "1. 持续关注下拉词和相关搜索的变化趋势",
            "2. 加强正面内容建设和品牌形象维护",
            "3. 建立定期监控机制（建议每周一次）",
            "4. 优化搜索引擎关键词，改善品牌搜索体验",
            "",
        ])
    else:
        report_lines.extend([
            "✅ **品牌声誉良好**",
            "",
            "当前未发现明显负面信息，建议：",
            "1. 建立常规监控机制，保持警惕",
            "2. 继续维护品牌形象",
            "",
        ])

    report_lines.extend([
        "---",
        "",
        f"## 附录",
        f"",
        f"- 监控时间: {timestamp}",
        f"- 监控范围: 百度搜索前3页、微信搜一搜前2页",
        f"- 负面词汇库: {sum(len(v) for v in NEGATIVE_KEYWORDS.items())} 个关键词",
        f"- 下拉词/相关搜索专项词库: {len(SUGGESTION_NEGATIVE_KEYWORDS)} 个敏感词",
        f"",
        f"*报告由品牌声誉监控系统自动生成*"
    ])

    return "\n".join(report_lines), date_str

# ==================== 主程序 ====================

def main():
    """主程序"""
    print("=" * 60)
    print("品牌声誉监控系统 v2.1")
    print("新增：下拉词和相关搜索词专项监控（优化版）")
    print("=" * 60)
    print()

    # 创建报告目录
    date_str = datetime.now().strftime("%Y%m%d")
    report_dir = os.path.join(REPORT_DIR, f"监控报告-{date_str}")
    os.makedirs(report_dir, exist_ok=True)

    # 执行监控
    baidu_data = {}
    wechat_data = {}

    keywords = MONITORED_KEYWORDS

    # 百度搜索
    print("📊 开始百度搜索监控...")
    for keyword in keywords:
        data = search_baidu(keyword)
        if data:
            baidu_data[keyword] = data
        print()

    # 微信搜索
    print("📱 开始微信搜一搜监控...")
    for keyword in keywords:
        data = search_wechat(keyword)
        if data:
            wechat_data[keyword] = data
        print()

    # 生成报告
    print("📝 生成监控报告...")

    # 生成 Markdown 报告
    report_content, date_str = generate_report(keywords, baidu_data, wechat_data)
    report_file_md = os.path.join(report_dir, f"品牌监控报告-{date_str}.md")
    with open(report_file_md, 'w', encoding='utf-8') as f:
        f.write(report_content)

    # 生成 HTML 报告
    html_content, _ = generate_html_report(keywords, baidu_data, wechat_data)
    if html_content:
        report_file_html = os.path.join(report_dir, f"品牌监控报告-{date_str}.html")
        with open(report_file_html, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f"✅ 报告已保存:")
        print(f"   - Markdown: {report_file_md}")
        print(f"   - HTML:     {report_file_html}")
    else:
        print(f"✅ Markdown 报告已保存: {report_file_md}")
        print(f"⚠️  HTML 报告生成失败，请检查配置")

    print()

    # 显示摘要
    total_baidu = sum(len(d.get("negative_results", [])) for d in baidu_data.values())
    total_wechat = sum(len(d.get("negative_results", [])) for d in wechat_data.values())
    total_suggestions = sum(len(d.get("suggestions", [])) for d in baidu_data.values())
    total_related = sum(sum(1 for r in d.get("related_searches", []) if r["negatives"]) for d in baidu_data.values())

    print("📊 监控摘要:")
    print(f"  - 百度负面结果: {total_baidu} 条")
    print(f"  - 📉 下拉词负面: {total_suggestions} 条 ⚠️")
    print(f"  - 🔍 相关搜索负面: {total_related} 条 ⚠️")
    print(f"  - 微信负面文章: {total_wechat} 条")
    print(f"  - 总计: {total_baidu + total_wechat} 条")
    print(f"  - 下拉词+相关搜索: {total_suggestions + total_related} 条")
    print()
    print("=" * 60)

    # 可选：打开报告
    try:
        subprocess.run(['open', report_dir])
    except:
        pass

    return 0

if __name__ == "__main__":
    sys.exit(main())
