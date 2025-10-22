from docx import Document

def create_test_document():
    doc = Document()
    doc.add_heading('测试文档', 0)
    doc.add_paragraph('这是一个测试文档，用于验证文档稽核系统的功能。')
    doc.add_paragraph('测试内容：')
    doc.add_paragraph('- 数值测试：0, 0.00, 3.14159, 2.5')
    doc.add_paragraph('- 条件测试：合同需要签字，付款需要发票')
    doc.add_paragraph('- 变量测试：__变量名__，_下划线变量_')
    doc.add_paragraph('- 时间测试：2024年1月1日，2023-12-31')
    doc.add_paragraph('测试数据：')
    doc.add_paragraph('- 环比上升了5%')
    doc.add_paragraph('- 付款金额为1000元')
    doc.add_paragraph('- 合同编号为ABC123')
    doc.add_paragraph('结束测试。')
    doc.save('test_document_real.docx')
    print('DOCX文件创建成功')

if __name__ == '__main__':
    create_test_document()
