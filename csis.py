from DrissionPage import ChromiumPage, ChromiumOptions
import json
import os
import re
import time

def sanitize_filename(filename):
    """清洗文件名，防止非法字符导致报错"""
    return re.sub(r'[\\/*?:"<>|]', "", filename).strip()

def scrape_csis_full_articles():
    print("正在启动 DrissionPage (列表页正则暴力截胡模式)...")
    
    co = ChromiumOptions()
    co.incognito() 
    co.set_argument('--disable-extensions') 
    co.mute(True) 
    co.set_load_mode('none') 
    
    page = ChromiumPage(co)

    # ================= 1. 获取目录页链接 =================
    list_url = "https://www.csis.org/analysis"
    print(f"正在访问文章列表: {list_url}")
    page.get(list_url)
    
    links_to_scrape = []
    
    if not page.ele('.views-row', timeout=15):
        print("未找到文章列表，网页加载失败。")
        page.quit()
        return

    # 等待几秒钟，确保所有的列表内容都已经渲染完毕
    time.sleep(2)

    rows = page.eles('.views-row')
    for row in rows:
        headline_tag = row.ele('.hocus-headline', timeout=0)
        if not headline_tag or not headline_tag.link:
            continue
            
        title = headline_tag.text
        link = headline_tag.link
        
        # ========================================================
        # 【核心杀招】：直接在列表页的卡片上，用正则表达式生抠 HTML！
        # ========================================================
        raw_html = row.html  # 直接获取整个卡片的底层源码
        
        # 1. 抓取作者 (精准锁定 contributor--item)
        # 用正则匹配：找出所有在 contributor--item 标签里的文字
        author_matches = re.findall(r'contributor--item[^>]*>([^<]+)<', raw_html)
        
        if author_matches:
            clean_authors = []
            for a in author_matches:
                # 强行剥离人名前后的空格、换行、以及多余的逗号
                clean_name = a.replace("and", "").strip(" ,\n\t")
                if clean_name:
                    clean_authors.append(clean_name)
            author = ", ".join(clean_authors)
        else:
            author = ""

        # 2. 抓取日期 (认准 "— April 15, 2026" 这个格式)
        date = "Date not found"
        # 正则含义：寻找破折号后面的 "月份 数字, 年份"
        date_match = re.search(r'—\s*([A-Z][a-z]+\s\d{1,2},\s\d{4})', raw_html)
        if date_match:
            date = date_match.group(1).strip()
        else:
            # 备用正则：如果没有破折号，直接在源码里找日期格式
            date_match_backup = re.search(r'([A-Z][a-z]+\s\d{1,2},\s\d{4})', raw_html)
            if date_match_backup:
                date = date_match_backup.group(1).strip()
        # ========================================================

        links_to_scrape.append({
            "title": title,
            "link": link,
            "author": author,
            "date": date
        })
            
    print(f"成功扫描到 {len(links_to_scrape)} 篇文章的干净元数据！")
    
    # 打印出来给你检查一下第一层截胡是否成功
    for idx, item in enumerate(links_to_scrape):
        print(f"预备抓取 [{idx+1}] 作者: {item['author']} | 日期: {item['date']}")

    print("\n准备进入内页抽正文...")

    # ================= 2. 配置保存路径 =================
    script_dir = os.path.dirname(os.path.abspath(__file__)) 
    scraper_dir = os.path.dirname(script_dir)               
    root_dir = os.path.dirname(scraper_dir)                 
    target_folder = os.path.join(root_dir, "input")         
    
    if not os.path.exists(target_folder):
        os.makedirs(target_folder)

    success_count = 0

    # ================= 3. 逐个进入内页，【只管正文】 =================
    for item in links_to_scrape:
        print(f"\n[{success_count+1}/{len(links_to_scrape)}] 正在抓取正文: {item['title']}")
        
        try:
            start_time = time.time()
            page.get(item['link'])
            
            page.ele('tag:main', timeout=10) or page.ele('.wysiwyg-wrapper', timeout=10)
            page.scroll.to_half()
            time.sleep(0.5)

            # --- 抓取 Body (纯排版标签收割法) ---
            body_paragraphs = []
            core_containers = page.eles('.wysiwyg-wrapper') or page.eles('.text-block')
            
            if core_containers:
                for container in core_containers:
                    tags = container.eles('xpath:.//p | .//h2 | .//h3 | .//h4 | .//li')
                    for tag in tags:
                        txt = tag.text.strip()
                        if txt:
                            body_paragraphs.append(txt)
            
            if not body_paragraphs:
                main_area = page.ele('tag:main') or page.ele('tag:article') or page
                tags = main_area.eles('xpath:.//p')
                for tag in tags:
                    txt = tag.text.strip()
                    if txt and len(txt) > 20: 
                        body_paragraphs.append(txt)

            body = "\n\n".join(body_paragraphs) if body_paragraphs else "未找到有效正文内容"

            # --- 组装与保存 ---
            article_data = {
                "title": item['title'],
                "author": item['author'], # 直接用外面截好的
                "institution": "CSIS",
                "date": item['date'],     # 直接用外面截好的
                "body": body,
                "link": item['link']
            }

            safe_title = sanitize_filename(item['title'])
            if not safe_title:
                safe_title = f"Untitled_Article_{success_count}"
                
            filename = f"{safe_title}.json"
            file_path = os.path.join(target_folder, filename)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(article_data, f, ensure_ascii=False, indent=4)
                
            elapsed = round(time.time() - start_time, 2)
            print(f" -> 成功保存！获取 {len(body)} 字。")
            success_count += 1
            
        except Exception as e:
            print(f" -> 抓取失败: {e}")

    print(f"\n--- 任务结束！成功提取 {success_count} 篇文章保存至 {target_folder} ---")
    page.quit()

if __name__ == "__main__":
    scrape_csis_full_articles()