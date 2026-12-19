from .answer import answer

def build_ui(retriever,generator):
    import gradio as gr
    def respond(question,public_query):
        r=answer(question,retriever,generator,public_query=public_query or None)
        return r['answer'],r
    return gr.Interface(fn=respond,inputs=[gr.Textbox(label='Вопрос'),gr.Textbox(label='Отдельный публичный запрос (необязательно; без конфиденциальных данных)')],outputs=[gr.Textbox(label='Ответ'),gr.JSON(label='Источники и статусы')],title='EvidenceRAG',description='Локальная база знаний. Внешний поиск только по отдельному публичному запросу.',analytics_enabled=False)
