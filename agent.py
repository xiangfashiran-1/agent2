#安装&import依赖
#终端运行
#pip install langchain
#pip install uuid
#pip install pydantic
import os
import json
import sys
from typing import List, Optional, Dict, Any, Tuple, Union
from uuid import UUID

from langchain.memory import ConversationTokenBufferMemory
from langchain.tools.render import render_text_description
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser
from langchain_core.outputs import GenerationChunk, ChatGenerationChunk, LLMResult
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import StructuredTool
from langchain_openai import ChatOpenAI
import google.generativeai as genai
from pydantic_ai import Agent
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic import BaseModel, Field, ValidationError
# 导入tools文件所有内容

import requests
import tools
print("tools module path:", tools.__file__)
print("tools module attributes:", dir(tools))
from system_prompt import prompt_text, final_prompt
from dotenv import load_dotenv
load_dotenv()  # 加载 .env 文件

#编程工具类
class Action(BaseModel):
    """结构化定义工具的属性"""
    name: str = Field(description="工具或指令名称")
    args: Optional[Dict[str, Any]] = Field(description="工具或指令参数，由参数名称和参数值组成")


class MyPrintHandler(BaseCallbackHandler):
    """自定义LLM CallbackHandler，用于打印大模型返回的思考过程"""
    def __init__(self):
        BaseCallbackHandler.__init__(self)

    def on_llm_new_token(
            self,
            token: str,
            *,
            chunk: Optional[Union[GenerationChunk, ChatGenerationChunk]] = None,
            run_id: UUID,
            parent_run_id: Optional[UUID] = None,
            **kwargs: Any,
    ) -> Any:
        end = ""
        content = token + end
        sys.stdout.write(content)
        sys.stdout.flush()
        return token

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> Any:
        end = ""
        content = "\n" + end
        sys.stdout.write(content)
        sys.stdout.flush()
        return response

#定义agent
class MyAgent:
    def __init__(
            self,
            llm=None,
            tools=None,
            prompt: str = "",
            final_prompt: str = "",
            max_thought_steps: Optional[int] = 10,
    ):
        if tools is None:
            tools = []
        if llm is None:
            llm = GeminiChatModel(
                api_url=os.getenv("GEMINI_API_URL"),
                api_key=os.getenv("GEMINI_API_KEY"),
                model="gemini-2.5-pro"
            )
        self.llm = llm
        self.tools = tools
        self.final_prompt = PromptTemplate.from_template(final_prompt)
        self.max_thought_steps = max_thought_steps
        self.output_parser = PydanticOutputParser(pydantic_object=Action)
        self.prompt = self.__init_prompt(prompt)
        self.verbose_printer = MyPrintHandler()

    def __init_prompt(self, prompt):
         return PromptTemplate.from_template(prompt).partial(
            tools=render_text_description(self.tools),
            format_instructions=self.__chinese_friendly(
                self.output_parser.get_format_instructions(),
            )        
        )
                            

    def run(self, task_description):
        """Agent主流程"""
        thought_step_count = 0
        agent_memory = []

        # 初始化记忆
        agent_memory.append({"input": "\ninit", "output": "\n开始"})

        while thought_step_count < self.max_thought_steps:
            print(f">>>>Round: {thought_step_count}<<<<")
            action, response = self.__step(
                task_description=task_description,
                memory=agent_memory
            )

            if action.name == "FINISH":
                break

            observation = self.__exec_action(action)
            print(f"----\nObservation:\n{observation}")

            self.__update_memory(agent_memory, response, observation)
            thought_step_count += 1

        if thought_step_count >= self.max_thought_steps:
            reply = "抱歉，我没能完成您的任务。"
        else:
            final_prompt_str = self.final_prompt.format(
                task_description=task_description,
                memory=str(agent_memory)
            )
            # 拼接思考过程和最终回复
            thought_process = "\n".join(
                [f"思考过程{idx}:\n{step['input']}\n{step['output']}" for idx, step in enumerate(agent_memory)]
            )
            reply = f"{thought_process}\n\n最终回复：{self.llm.invoke(final_prompt_str)}"

        return reply

    def __step(self, task_description, memory) -> Tuple[Action, str]:
        response = ""
        prompt_str = self.prompt.format(
            task_description=task_description,
            tools=render_text_description(self.tools),
            memory=str(memory),
            format_instructions=self.__chinese_friendly(
                self.output_parser.get_format_instructions()
            )
        )
        for s in self.llm.stream(prompt_str):
            response += s
        action = self.output_parser.parse(response)
        return action, response

    def __exec_action(self, action: Action) -> str:
        observation = "没有找到工具"
        for tool in self.tools:
            if tool.name == action.name:
                try:
                    # 执行工具
                    observation = tool.run(action.args)
                except ValidationError as e:
                    # 工具的入参异常
                    observation = (
                        f"Validation Error in args: {str(e)}, args: {action.args}"
                    )
                except Exception as e:
                    # 工具执行异常
                    observation = f"Error: {str(e)}, {type(e).__name__}, args: {action.args}"

        return observation

    @staticmethod
    def __update_memory(agent_memory, response, observation):
        agent_memory.append({"input": response, "output": "\n返回结果:\n" + str(observation)})

    @staticmethod
    def __chinese_friendly(string) -> str:
        lines = string.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('{') and line.endswith('}'):
                try:
                    lines[i] = json.dumps(json.loads(line), ensure_ascii=False)
                except:
                    pass
        return '\n'.join(lines)

class GeminiChatModel:
    def __init__(self, api_url, api_key, model="gemini-2.5-pro"):
        self.api_url = api_url
        self.api_key = api_key
        self.model = model

    def invoke(self, prompt):
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}]
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        response = requests.post(self.api_url, json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        # 假设返回格式为 {"choices": [{"message": {"content": "..."}}]}
        return response.json()["choices"][0]["message"]["content"]

    def stream(self, prompt, **kwargs):
        yield self.invoke(prompt)

#测试
if __name__ == "__main__":
    my_agent = MyAgent(
        tools=[tools.search_train_ticket_tool, tools.purchase_train_ticket_tool, tools.finish_placeholder],
        prompt=prompt_text,
        final_prompt=final_prompt,
    )

    task = "帮我买24年6月1日早上从北京去上海的火车票"
    reply = my_agent.run(task)
    print(reply)
