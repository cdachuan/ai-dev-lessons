# 0044 面向用户的 Agent 应用

- **状态**: pushed（2026-10-18 cron 推送，待用户确认）
- **课程路线**: P6 应用课；42课（结果验证与自我修正）10-18第3次未确认，按38课先例兜底done后顺延（43已done跳过）
- **课件**: lessons/0044-user-facing-agent-app.html（2026-09-20 预生成）

## 核心内容
- 动机：43课作品是命令行的，面试官/HR 试用要 pip install + python main.py——大部分人在这步放弃；Streamlit 让作品从「需要会 Python 才能用」变成「打开浏览器就能用」
- Streamlit 定位：纯 Python 写 Web 界面，不写 HTML/CSS/JS，5 分钟出原型；适合 demo/求职作品，不适合生产（面试要能讲清：demo 用 Streamlit，生产可用 Flask/FastAPI 或托管平台，45课详讲）
- 最小页面三件套：st.title / st.file_uploader(type=["csv"]) / st.text_input + st.button；运行 `streamlit run app.py` 自动开 localhost:8501
- 接入 43 课 Agent 四要素：①文件上传存本地 data/ 目录（write_bytes）②数据画像（agent.tools.profile → st.json）③会话记录存 st.session_state.history ④历史会话展示 + st.download_button 下载报告
- 关键设计决策表：界面=Streamlit（快）、文件=本地目录（简单）、会话=session_state（重启清空但demo够用）、下载=download_button（一行代码）

## 与前课衔接
- 直接承接 43 课作品（insight_agent_mvp），把命令行变 Web 界面
- 呼应 36 课部署阶梯（Streamlit Cloud 免费托管是其中一级）
- 下一课 45（工程化进阶+部署）会接续部署路径

## 动手任务
1. `pip install streamlit`
2. 项目根建 app.py，先跑最小页面
3. `streamlit run app.py` 确认浏览器打开
4. 参考完整版接入 Agent（run_agent + save_trace）
5. 截图放 README——简历上的「效果展示」

## 待确认
- 小测：求职作品快速演示选哪种方式，正解 B（Streamlit 最快最省事）
- 干扰项：A React+Vercel（太重）/ C Flask+前端两套栈（投入产出比低）/ D 不做界面（试用门槛高）
- 用户答对 B 后标记 done
