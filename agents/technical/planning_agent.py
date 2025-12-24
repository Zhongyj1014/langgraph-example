from langchain_core.prompts import ChatPromptTemplate
from agents.technical.prompts import PLANNER_PROMPT
from langchain_core.output_parsers import JsonOutputParser
from core.llm import get_llm

planner_prompt = ChatPromptTemplate.from_template(PLANNER_PROMPT)

planner_agent = planner_prompt | get_llm() | JsonOutputParser()
