from langchain_core.prompts import ChatPromptTemplate
from agents.technical.prompts import COACH_PROMPT
from langchain_core.output_parsers import JsonOutputParser
from core.llm import get_llm

coach_prompt = ChatPromptTemplate.from_template(COACH_PROMPT)

coach_agent = coach_prompt | get_llm() | JsonOutputParser()
