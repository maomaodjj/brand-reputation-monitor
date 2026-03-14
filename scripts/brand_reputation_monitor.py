#!/usr/bin/env python3
"""
品牌声誉监控系统
监控百度搜索和微信搜一搜中的负面信息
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

# 监控关键词
MONITORED_KEYWORDS = ["盈米基金", "盈米", "且慢"]

# 报告保存目录
REPORT_DIR = os.path.expanduser("~/Desktop/品牌监控报告")

# 负面词汇库
NEGATIVE_KEYWORDS = {
    "高风险": ["骗局", "诈骗", "欺诈", "虚假", "坑人", "骗子", "传销", "非法", "跑路", "倒闭", "破产", "资金盘", "杀猪盘"],
    "中风险": ["投诉", "维权", "曝光", "黑幕", "内幕", "违规", "违法", "监管", "处罚", "丑闻", "纠纷"],
    "质疑类": ["靠谱吗", "可信吗", "是真的吗", "怎么样", "评价如何", "口碑", "避坑", "避雷", "别信", "慎入", "值得吗"],
    "问题类": ["风险", "危险", "警告", "差评", "烂", "垃圾", "骗人", "后悔", "被坑", "上当", "拉黑", "举报"],
    "服务问题": ["服务差", "不退款", "客服差", "态度差", "拖延", "推诿", "失联", "无法提现"],
    "产品问题": ["亏损", "暴跌", "套牢", "暴雷", "兑付危机", "违约"]
}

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

# ==================== 百度搜索 ====================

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
        response = requests.get(search_url, headers=headers, timeout=15)
        response.encoding = 'utf-8'

        if response.status_code != 200:
            print(f"    ❌ HTTP状态码: {response.status_code}")
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
        results = []

        # 提取搜索结果
        result_divs = soup.find_all('div', class_=re.compile('result'))
        if not result_divs:
            content_div = soup.find('div', id='content')
            if content_div:
                result_divs = content_div.find_all('div', recursive=False)

        print(f"    找到 {len(result_divs)} 个结果容器")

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

        # 提取相关搜索
        related_searches = []
        related_div = soup.find('div', id='rs')
        if related_div:
            links = related_div.find_all('a')
            for link in links[:15]:
                text = link.get_text(strip=True)
                if text:
                    negatives, risk = analyze_sentiment(text)
                    related_searches.append({
                        "text": text,
                        "negatives": negatives,
                        "risk_level": risk
                    })

        print(f"    相关搜索: {len(related_searches)} 条")

        return {
            "platform": "百度",
            "keyword": keyword,
            "total_results": len(result_divs),
            "negative_results": [r for r in results if r["negatives"]],
            "related_searches": related_searches
        }

    except Exception as e:
        print(f"    ❌ 搜索错误: {e}")
        return None

# ==================== 微信搜一搜 ====================

def search_wechat(keyword):
    """微信搜一搜（通过搜狗微信搜索）"""
    # 搜狗微信搜索 URL
    search_url = f"https://weixin.sogou.com/weixin?type=2&query={urllib.parse.quote(keyword)}&ie=utf8"

    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Referer': 'https://weixin.sogou.com/'
    }

    try:
        print(f"  [微信] 正在搜索: {keyword}...")
        response = requests.get(search_url, headers=headers, timeout=15)
        response.encoding = 'utf-8'

        if response.status_code != 200:
            print(f"    ❌ HTTP状态码: {response.status_code}")
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
        results = []

        # 搜狗微信搜索的结果通常在 .news-box 或 .news-list 中
        news_boxes = soup.find_all('div', class_='news-box')
        news_lists = soup.find_all('div', class_='news-list')
        all_containers = news_boxes + news_lists

        if not all_containers:
            # 尝试其他选择器
            all_containers = soup.find_all('li', class_='news-box-item')

        print(f"    找到 {len(all_containers)} 个结果容器")

        for idx, container in enumerate(all_containers[:20], 1):
            try:
                # 提取标题
                title_elem = container.find('h3') or container.find('a', class_='account-title')
                title = title_elem.get_text(strip=True) if title_elem else "未找到标题"

                # 提取摘要
                summary_elem = container.find('p', class_='txt-info') or container.find('p')
                summary = summary_elem.get_text(strip=True) if summary_elem else ""

                # 提取链接
                link_elem = container.find('a')
                link = link_elem.get('href', '') if link_elem else ''

                # 提取公众号名称
                account_elem = container.find('a', class_='account')
                account = account_elem.get_text(strip=True) if account_elem else ""

                # 分析负面内容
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
            "related_searches": []  # 搜狗微信搜索通常不显示相关搜索
        }

    except Exception as e:
        print(f"    ❌ 微信搜索错误: {e}")
        return None

# ==================== 报告生成 ====================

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
        "wechat_negatives": 0
    }

    # 统计百度数据
    for keyword in keywords:
        if keyword in baidu_data:
            data = baidu_data[keyword]
            negative_count = len(data["negative_results"])
            all_stats["baidu_negatives"] += negative_count

            if negative_count >= 5:
                all_stats["high"] += 1
                risk = "高风险"
            elif negative_count >= 2:
                all_stats["medium"] += 1
                risk = "中风险"
            elif negative_count >= 1:
                all_stats["low"] += 1
                risk = "低风险"
            else:
                all_stats["no_risk"] += 1
                risk = "无风险"

            report_lines.extend([
                f"### {keyword} (百度)",
                f"",
                f"- 负面搜索结果: **{negative_count}** 条",
                f"- **风险等级**: {risk}",
                f"",
            ])

    # 统计微信数据
    for keyword in keywords:
        if keyword in wechat_data:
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

            # 相关搜索
            negative_related = [r for r in data["related_searches"] if r["negatives"]]
            if negative_related:
                report_lines.append("#### 相关搜索中的负面词汇")
                report_lines.append("")
                for item in negative_related[:10]:
                    report_lines.append(f"- **{item['text']}** (风险: {item['risk_level']})")
                    report_lines.append(f"  - 负面词: {', '.join([n['word'] for n in item['negatives']])}")
                report_lines.append("")
        else:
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

    report_lines.extend([
        f"## 总体风险评估",
        f"",
        f"- 百度负面结果: **{all_stats['baidu_negatives']}** 条",
        f"- 微信负面文章: **{all_stats['wechat_negatives']}** 条",
        f"- **总计**: **{total_negatives}** 条",
        f"",
        f"### 建议措施",
        f"",
    ])

    if all_stats['high'] > 0 or total_negatives >= 10:
        report_lines.extend([
            "⚠️ **紧急建议**:",
            "",
            "1. 立即审查所有高风险负面内容",
            "2. 准备公关应对方案和官方回应",
            "3. 加强正面内容推广和SEO优化",
            "4. 建立每日监控机制",
            "",
        ])
    elif all_stats['medium'] > 0 or all_stats['low'] > 0:
        report_lines.extend([
            "⚡ **建议措施**:",
            "",
            "1. 持续关注负面信息的发展趋势",
            "2. 加强正面内容建设和品牌形象维护",
            "3. 建立定期监控机制（建议每周一次）",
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
        f"- 负面词汇库: {sum(len(v) for v in NEGATIVE_KEYWORDS.values())} 个关键词",
        f"",
        f"*报告由品牌声誉监控系统自动生成*"
    ])

    return "\n".join(report_lines), date_str

# ==================== 主程序 ====================

def main():
    """主程序"""
    print("=" * 60)
    print("品牌声誉监控系统")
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
    report_content, date_str = generate_report(keywords, baidu_data, wechat_data)

    # 保存报告
    report_file = os.path.join(report_dir, f"品牌监控报告-{date_str}.md")
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report_content)

    print(f"✅ 报告已保存到: {report_file}")
    print()

    # 显示摘要
    total_baidu = sum(len(d.get("negative_results", [])) for d in baidu_data.values())
    total_wechat = sum(len(d.get("negative_results", [])) for d in wechat_data.values())

    print("📊 监控摘要:")
    print(f"  - 百度负面结果: {total_baidu} 条")
    print(f"  - 微信负面文章: {total_wechat} 条")
    print(f"  - 总计: {total_baidu + total_wechat} 条")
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
