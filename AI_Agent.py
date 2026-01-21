import os
import pandas as pd
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from crewai import Agent, Task, Crew
from sites_crawler_package import clien, mlbpark, theqoo
import asyncio

# 환경 변수 로드
load_dotenv()

# Google Generative AI 초기화
llm = ChatGoogleGenerativeAI(
    model="gemini-pro",
    verbose=True,
    temperature=0.5,
    google_api_key="AIzaSyAGXxuwDdBIwgzzu8zU8nPf25v8U4OOwvM",
)

llm2 = ChatGoogleGenerativeAI(
    model="gemini-1.5-flash",
    verbose=True,
    temperature=0.5,
    google_api_key="AIzaSyAGXxuwDdBIwgzzu8zU8nPf25v8U4OOwvM",
)

# 에이전트 초기화
AgentCEO = Agent(
    role="CEO",
    goal="clien.py가 30분에 한번씩 크롤링을 하여 결과값인 clien.csv 파일을 보낼 수 있도록 명령을 지속적으로 내린다",
    backstory="CEO",
    verbose=True,
    llm=llm,
)

checker = Agent(
    role="냉철한 선택자 겸 검수원",
    goal="요구조건에 맞는 글을 선택하고 결과가 요구조건에 맞는지 검수하여 요구조건에 맞는 결과를 이끌어낸다",
    backstory="주어진 일을 성실히 하는 Agent",
    verbose=True,
    llm=llm,
)

writer = Agent(
    role="글쓰는 에디터",
    goal="요구조건에 맞는 글을 작성한다",
    backstory="글쓰는 Agent",
    verbose=True,
    llm=llm,
)

editor = Agent(
    role="편집자",
    goal="작성된 글을 편집한다",
    backstory="글을 읽고 편집하는 Agent",
    verbose=True,
    llm=llm,
)


async def run_crawling():
    """
    크롤러를 실행하고 결과 파일을 생성하는 함수
    """
    while True:
        try:
            sites_list= ["clien", "mlbpark", "theqoo"]

            for i in range(len(sites_list)):
                site = sites_list[i]
                if site == "clien":
                    clien.crawl()
                elif site == "mlbpark":
                    mlbpark.crawl()
                elif site == "theqoo":
                    theqoo.crawl()
                print(f"{site}.py 실행 완료")

                csv_file_path = f"{site}.csv"
                # 새로 생성된 clien.csv 파일 확인
                if os.path.exists(csv_file_path):
                    print(f"{csv_file_path} 파일이 생성되었습니다.")
                    process_csv(site, csv_file_path)
                else:
                    raise FileNotFoundError(f"{csv_file_path} 파일을 찾을 수 없습니다.")
        except Exception as e:
            print(f"크롤링 중 오류 발생: {e}")
            print("다시 시도합니다.")
        else:
            break


def process_csv(site, csv_file_path):
    """
    새로운 CSV 파일을 읽고 블로그 생성 작업을 수행하는 함수
    """
    while True:
        try:
            output_content = generate_blog_title(site, csv_file_path)
            print(f"Blog titles generated and saved to {output_content}")
            generate_blog_content(site)  # 수정된 블로그 생성 수행
            break
        except Exception as e:
            print(f"CSV 처리 중 오류 발생: {e}")
            print("다시 시도합니다.")


def generate_blog_title(site, csv_file_path):
    if not os.path.exists(csv_file_path):
        raise FileNotFoundError(f"No such file or directory: '{csv_file_path}'")

    # CSV 파일 읽기
    df = pd.read_csv(csv_file_path)
    selected_content = df.to_dict()

    prompt = f"""
    제목: {selected_content['title']}
    조회 수: {selected_content['view']}
    
    이건 지금 커뮤니티의 인기글을 가져온거야. 이 중에서 조회수, 추천수, 비추천수, 댓글수를 종합해서 가장 화제가 되는 글 5개를 선택해서 인덱스를 나열해줘
    """

    task = Task(
        description=prompt,
        agent=checker,
        expected_output="선택된 글의 인덱스 나열",
        output_file="blog_title.md",
    )

    crew = Crew(
        agents=[checker],
        tasks=[task],
        verbose=5,
    )

    # 에이전트를 사용하여 작업 수행
    print(f"Prompt for checker: {prompt}")
    result = crew.kickoff()

    trend_idx = result.raw.split(",")
    trend = pd.DataFrame(columns=df.columns)
    for i in range(5):
        trend.loc[i] = df.loc[int(trend_idx[i].lstrip())]

    # trend to csv
    trend.to_csv(f"{site}_trend.csv", index=False)

    # 작업 수행 후 결과를 반환
    output_file_path = f"{site}_blog_title.md"
    trend_titles = trend["title"].tolist()
    with open(output_file_path, "w", encoding="utf-8") as file:
        file.write("\n".join(trend_titles))

    print(f"Result from checker: {result}")


def generate_blog_content(site):
    if not os.path.exists(f"{site}_trend.csv"):
        raise FileNotFoundError(f"No such file or directory: '{site}_trend.csv'")

    # CSV 파일 읽기
    df = pd.read_csv(f"{site}_trend.csv")

    selected_content = df.to_dict()

    prompt = f"""
    제목: {selected_content['title']}
    링크: {selected_content['url']}
    내용: {selected_content['content']}
    작성자: {selected_content['author']}
    게시일: {selected_content['publishedAt']}
    좋아요 수: {selected_content['good']}
    싫어요 수: {selected_content['bad']}
    조회 수: {selected_content['view']}
    댓글 수: {selected_content['comments']}
    
    이건 지금 커뮤니티의 인기글 5개의 제목, 링크, 내용 등 정보를 가져온거야.
    이 내용들을 바탕으로 각각의 내용에 맞게 5개의 블로그 포스트를 작성해줘.
    서론, 본론, 결론의 구조를 잘 지키고, 대략 500글자 내외로 마크다운 형식으로 작성해줘.
    도입부와 주요 문단을 나누고 마크다운 형식으로 읽기 편하게 글을 작성해줘. 그리고 각 글 사이에 '---'을 붙여줘
    예를 들어 
        ---title
        content
        ---title
        content
        이런 식으로 작성해줘
    """

    task = Task(
        description=prompt,
        agent=writer,
        expected_output="작성된 글",
    )

    edit = Task(
        description="작성된 글을 검수하고 조건에 맞는 글인지 확인해줘. 확인해야할 조건은 서론, 본론, 결론의 구조를 잘 지켰는지, 대략 500글자 내외로 작성했는지, 마크다운 형식으로 작성했는지, 도입부와 주요 문단을 나누었는지, 읽기 편하게 작성했는지, 각 글 사이에 '---'을 붙였는지, 글의 개수가 5개가 맞는지 확인해줘",
        agent=editor,
        expected_output="검수를 거쳐 조건에 맞게 작성됐는지 확인",
    )

    crew = Crew(
        agents=[writer],
        tasks=[task],
        verbose=5,
    )

    # 에이전트를 사용하여 작업 수행
    print(f"Prompt for writer: {prompt}")
    result = crew.kickoff()

    # 결과 분할 후 길이 확인
    result_list = result.raw.split("---")
    if len(result_list) < 6:  # 5개의 포스트 + 마지막 구분자 기준
        raise ValueError(f"Expected at least 5 posts but got {len(result_list)-1}")

    # 각 포스트를 개별 파일로 저장
    for i in range(1, 6):
        output_file_path = f"./blog_content/{site}/{df['title'][i-1]}.md"

        with open(output_file_path, "w", encoding="utf-8") as file:
            file.write(result_list[i])

    print(f"Result from writer: {result}")
    return output_file_path


async def run():
    current_task = None
    while True:
        if current_task:
            current_task.cancel()
            try:
                await current_task
            except asyncio.CancelledError:
                print("이전 작업이 취소되었습니다.")

        current_task = asyncio.create_task(run_crawling())
        await asyncio.sleep(1800)


if __name__ == "__main__":
    asyncio.run(run())