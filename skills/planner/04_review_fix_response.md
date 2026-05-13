# review_fix_response

agent: planner
format: single_skill

## 4. review_fix_response
触发时机：评审驳回 / 部分通过  
入参：final_doc_path:string, reject_comments:array, conditional_list:array  
出参：fixed_doc_path:string, reply_list:array  
作用：按评审意见整改，支持部分整改无需重走全流程。
