import gradio as gr
import os
from AI_Agent import run_crawling
import asyncio
import datetime
# from pdf import save_pdf

selected_blog_title = ""
selected_blog_content = ""
selected_site = "clien"
global blogs

ITEMS_PER_PAGE = 5

main_style = """
.search-group {
    max-width: 400px;
    margin-top: 25px;
}

.publish-group {
    max-width: 400px;
}

.blog-group {
    margin-top: 25px;
}

.title {
    text-align: left;
    padding-bottom: 10px;
    cursor: pointer;
}

.home-button {
    border-radius: 0;   
    width: 100px;
}

.button-underline {
    position: absolute;
    bottom: -5px; 
    left: 0;
    width: 100%;
    height: 2px;  
    background-color: #e5e7eb;  
}

.blog-list {
    background-color: white;
    border-radius: 10px;
    padding: 20px;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.dataframe-container table {
    width: 100% !important;
    height: auto !important;
}

.dataframe-container {
    overflow: hidden !important;
}
.dataframe-container::-webkit-scrollbar {
    display: none;
}
.dataframe-container {
    -ms-overflow-style: none;
    scrollbar-width: none;
}

/* .page-number input {
    width: 50px !important;
    text-align: center;
}

.page-navigation {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 10px;
} */

.nav-btn {
    min-width: 60px;
}

.save-btn {
    margin-top: -15px;
}

.blog_markdown {
    color: black;
}
.test{
    padding: 10px;
    radius: 10px;
}

"""


def load_titles():  # CSV 파일에서 상위 5개의 추천 수 높은 글을 추출하여 blog_title.md 생성
    global selected_site
    
    temp_path = f"{selected_site}_blog_title.md"
    with open(temp_path, "r", encoding="utf-8") as file:
        blog_title = file.read()
    return blog_title.split("\n")


# 초기화
def initialize_blogs():
    global blogs
    blogs = [{"title": title} for title in load_titles()]
    return update_blog_list(1)


def collect_and_generate(keyword):
    global selected_site
    
    if not keyword:
        return (
            "생성 오류! 키워드를 선택해주세요.",
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
        )
    elif keyword == "클리앙":
        selected_site = "clien"
    elif keyword == "더쿠":
        selected_site = "theqoo"
    elif keyword == "엠팍":
        selected_site = "mlbpark"
    #current_time = datetime.datetime.now().strftime("%Y년 %m월 %d일 %H:%M:%S")
    #result = f"수집 및 생성 결과 (생성 시간: {current_time})\n\n키워드: {keyword}\n\n블로그 제목을 생성했습니다."

    blog_list_data = initialize_blogs()  # 상위 5개 블로그 제목을 가져옵니다.
    return (
        gr.update(value=blog_list_data),
        gr.update(visible=True),
        gr.update(visible=True),
        gr.update(visible=True),
        gr.update(visible=True),
    )


def return_home():
    global selected_blog_title, selected_blog_content
    selected_blog_title = ""
    selected_blog_content = ""
    return (
        gr.update(visible=False),
        gr.update(visible=True),
        gr.update(visible=True),
        gr.update(visible=False),
        gr.update(value=None),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(value=None),
        gr.update(visible=False),
    )


def update_blog_list(page):
    global blogs
    start = (page - 1) * ITEMS_PER_PAGE
    end = start + ITEMS_PER_PAGE
    return [[blog["title"]] for blog in blogs[start:end]]


def handle_blog_click(evt: gr.SelectData):
    global selected_blog_title
    global selected_site

    title = evt.value
    selected_blog_title = title

    # "블로그를 불러오는 중입니다!" 메시지 표시
    loading_message = "블로그를 불러오는 중입니다!"
    update_content = gr.update(value=loading_message, visible=True, label=title)

    blog_content_path = f"./blog_content/{selected_site}/{title}.md"
    with open(blog_content_path, "r", encoding="utf-8") as file:
        content_text = file.read()

    return update_content, gr.update(value=content_text, visible=True, label=title)


def change_page(current, change):
    return current + change


def next_page(current_page):
    next_page = current_page + 1
    if next_page * ITEMS_PER_PAGE > len(blogs):
        next_page = current_page
    return next_page, update_blog_list(next_page)


def prev_page(current_page):
    prev_page = max(1, current_page - 1)
    return prev_page, update_blog_list(prev_page)


with gr.Blocks(css=main_style) as demo:
    gr.Markdown(
        "<h1 class='title' style='font-size: 48px; font-weight: 900; -webkit-text-stroke: 2px black;'>Trend Scout</h1>"
    )

    home_btn = gr.Button("Home", elem_classes="home-button")
    underline = gr.HTML("""<div class="button-underline"></div>""")

    with gr.Row():
        with gr.Column(scale=1):
            with gr.Group(elem_classes="search-group"):
                keyword = gr.Dropdown(
                    ["클리앙", "더쿠", "엠팍"], label="사이트", value="클리앙"
                )
                collect_btn = gr.Button("선택")

            with gr.Group(elem_classes="publish-group"):
                export_type = gr.Radio(["pdf", "메일링 리스트"], label="내보내기")
                export_btn = gr.Button("생성")

        with gr.Column(scale=1, elem_classes="blog-group"):
            blog_list = gr.Dataframe(
                headers=["제목"],
                row_count=(ITEMS_PER_PAGE, "fixed"),
                col_count=(1, "fixed"),
                value=[],
                interactive=False,
            )

            with gr.Row(elem_classes="page-navigation") as page:
                prev_btn = gr.Button("이전", elem_classes="nav-btn")
                page_number = gr.Number(
                    value=1,
                    label="페이지",
                    precision=0,
                    elem_classes="page-number",
                    visible=False,
                )
                next_btn = gr.Button("다음", elem_classes="nav-btn")

            with gr.Row():
                with gr.Group(elem_classes="blog_markdown"):
                    # gr.Markdown블로그 내용, 스크롤 가능, 높이 500px, 배경색 흰색, 패딩 10px
                    blog_content = gr.Markdown("블로그 내용", elem_classes="test")

            delete_btn = gr.Button("삭제", visible=False)
            save_btn = gr.Button("저장하기", visible=False, elem_classes="save-btn")

    collect_btn.click(
        collect_and_generate,
        inputs=[keyword],
        outputs=[ blog_list, page, save_btn, blog_content, delete_btn],
    )
    blog_list.select(handle_blog_click, outputs=[blog_content, blog_content])
    home_btn.click(
        return_home,
        inputs=[],
        outputs=[
            blog_list,
            page,
            blog_content,
            export_type,
            blog_content,
            delete_btn,
            keyword,
            save_btn,
        ],
    )

    prev_btn.click(prev_page, inputs=[page_number], outputs=[page_number, blog_list])
    next_btn.click(next_page, inputs=[page_number], outputs=[page_number, blog_list])

    demo.load(fn=initialize_blogs, inputs=[], outputs=blog_list)


def export(type):
    global selected_blog_title, selected_blog_content
    export_type = type

    if export_type == "pdf" and selected_blog_title and selected_blog_content:
        # PDF를 저장할 디렉토리 설정 (예: 현재 작업 디렉토리의 'pdfs' 폴더)
        save_dir = os.path.join(os.getcwd(), "pdfs")
        os.makedirs(save_dir, exist_ok=True)

        # pdf_path = save_pdf(selected_blog_title, selected_blog_content, save_dir)
        result = f"PDF가 성공적으로 저장되었습니다.\n경로: {pdf_path}"
        return (
            result,
            gr.update(visible=True),
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
        )
    else:
        result = "생성 실패"
        print(export_type, selected_blog_title, selected_blog_content)
        return (
            result,
            gr.update(visible=True),
            gr.update(visible=False),
            gr.update(visible=False),
            gr.update(visible=False),
        )


async def run():
    while True:
        asyncio.create_task(run_crawling())
        await asyncio.sleep(60)

async def launch_demo():
    await asyncio.to_thread(demo.launch, share=True, debug=True)

async def main():
    task1 = asyncio.create_task(run())
    task2 = asyncio.create_task(launch_demo())
    await asyncio.gather(task1, task2)

if __name__ == "__main__":
    asyncio.run(main())
    demo.launch(share=True, debug=True)
