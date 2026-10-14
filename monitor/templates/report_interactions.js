// 品牌监控报告交互脚本

// 页面加载完成后执行
window.addEventListener('DOMContentLoaded', function() {

    // 自动生成目录
    generateTableOfContents();

    // 实现平滑滚动
    initSmoothScrolling();

    // 自动展开第一个详情区块（可选）
    // document.querySelector('details')?.setAttribute('open', '');
});

/**
 * 自动生成目录
 * 扫描页面中的所有 h2 和 h3 标签，生成目录导航
 */
function generateTableOfContents() {
    const tocContainer = document.querySelector('.toc-list');
    if (!tocContainer) return;

    const headings = document.querySelectorAll('h2, h3');

    if (headings.length === 0) {
        tocContainer.innerHTML = '<p style="color: #6c757d;">暂无目录</p>';
        return;
    }

    let html = '';
    let currentLevel = 0;

    headings.forEach((heading, index) => {
        // 为标题添加 id，以便锚点跳转
        const id = 'section-' + index;
        heading.id = id;

        const level = parseInt(heading.tagName.substring(1));
        const text = heading.textContent.trim();

        if (level === 2) {
            // 一级目录项
            html += `<li><a href="#${id}">${text}</a></li>`;
            currentLevel = 2;
        } else if (level === 3) {
            // 二级目录项（缩进）
            html += `<li style="margin-left: 20px;"><a href="#${id}" style="font-size: 0.95em; color: #6c757d;">${text}</a></li>`;
        }
    });

    tocContainer.innerHTML = '<ul>' + html + '</ul>';
}

/**
 * 实现平滑滚动效果
 */
function initSmoothScrolling() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const href = this.getAttribute('href');

            // 忽略空锚点
            if (href === '#' || href === '#!') {
                e.preventDefault();
                return;
            }

            e.preventDefault();

            const targetElement = document.querySelector(href);

            if (targetElement) {
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

/**
 * 添加页面滚动时的阴影效果（可选）
 */
window.addEventListener('scroll', function() {
    const toc = document.querySelector('.toc');
    if (toc) {
        if (window.scrollY > 100) {
            toc.style.boxShadow = '0 4px 12px rgba(0, 0, 0, 0.08)';
        } else {
            toc.style.boxShadow = 'none';
        }
    }
});
