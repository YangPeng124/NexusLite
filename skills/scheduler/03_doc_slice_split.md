# doc_slice_split

agent: scheduler
format: single_skill

## 3. doc_slice_split
触发时机：文档定稿完成  
入参：final_doc_path:string, module_id:string  
出参：slice_list:array[slice_obj]  
作用：按三级标题切片，打权限标签，存入 slices 库。
