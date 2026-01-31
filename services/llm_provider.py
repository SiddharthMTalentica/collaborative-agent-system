"""
LLM Provider Abstraction
Supports OpenAI and Google Gemini with unified interface
With LangSmith tracing support
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import asyncio
import logging
from langsmith import traceable

logger = logging.getLogger(__name__)


class BaseLLMProvider(ABC):
    """Base class for LLM providers"""
    
    def __init__(self, api_key: str, model: str, temperature: float = 0.7, max_tokens: int = 2000):
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
    
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate text completion"""
        pass
    
    @abstractmethod
    async def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate JSON response"""
        pass
    
    @abstractmethod
    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ):
        """Generate streaming response"""
        pass
    
    @abstractmethod
    async def embed(self, text: str) -> List[float]:
        """Generate embeddings"""
        pass
    
    @abstractmethod
    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        pass


class OpenAIProvider(BaseLLMProvider):
    """OpenAI LLM Provider"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4",
        embedding_model: str = "text-embedding-3-small",
        temperature: float = 0.7,
        max_tokens: int = 2000
    ):
        super().__init__(api_key, model, temperature, max_tokens)
        self.embedding_model = embedding_model
        
        # Import OpenAI client
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(api_key=api_key)
        except ImportError:
            logger.error("OpenAI package not installed. Run: pip install openai")
            raise
    
    @traceable(name="openai_generate", run_type="llm")
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate text completion using OpenAI"""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        def _request_params(use_max_completion_tokens: bool) -> Dict[str, Any]:
            params = {
                "model": self.model,
                "messages": messages,
                "temperature": kwargs.get("temperature", self.temperature),
                **{k: v for k, v in kwargs.items() if k not in ["temperature", "max_tokens"]}
            }
            max_tokens = kwargs.get("max_tokens", self.max_tokens)
            if use_max_completion_tokens:
                params["max_completion_tokens"] = max_tokens
            else:
                params["max_tokens"] = max_tokens
            return params

        try:
            response = await self.client.chat.completions.create(
                **_request_params(use_max_completion_tokens=False)
            )
            return response.choices[0].message.content
        except Exception as e:
            err_text = str(e)
            if "max_tokens" in err_text and "max_completion_tokens" in err_text:
                logger.warning(
                    "OpenAI model does not support max_tokens; retrying with max_completion_tokens."
                )
                response = await self.client.chat.completions.create(
                    **_request_params(use_max_completion_tokens=True)
                )
                return response.choices[0].message.content
            logger.error(f"OpenAI generation error: {err_text}")
            raise
    
    @traceable(name="openai_generate_json", run_type="llm")
    async def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate JSON response using OpenAI"""
        import json
        
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        def _request_params(include_response_format: bool, use_max_completion_tokens: bool) -> Dict[str, Any]:
            params = {
                "model": self.model,
                "messages": messages,
                "temperature": kwargs.get("temperature", self.temperature),
                **{k: v for k, v in kwargs.items() if k not in ["temperature", "max_tokens"]}
            }
            max_tokens = kwargs.get("max_tokens", self.max_tokens)
            if use_max_completion_tokens:
                params["max_completion_tokens"] = max_tokens
            else:
                params["max_tokens"] = max_tokens
            if include_response_format:
                params["response_format"] = {"type": "json_object"}
            return params

        try:
            response = await self.client.chat.completions.create(
                **_request_params(include_response_format=True, use_max_completion_tokens=False)
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception as e:
            # Fallback when model doesn't support response_format=json_object
            err_text = str(e)
            if "response_format" in err_text and "json_object" in err_text:
                logger.warning(
                    "OpenAI model does not support response_format=json_object; retrying without it."
                )
                try:
                    response = await self.client.chat.completions.create(
                        **_request_params(include_response_format=False, use_max_completion_tokens=False)
                    )
                    content = response.choices[0].message.content
                    return json.loads(content)
                except Exception as retry_e:
                    logger.error(f"OpenAI JSON generation error (retry): {str(retry_e)}")
                    raise
            if "max_tokens" in err_text and "max_completion_tokens" in err_text:
                logger.warning(
                    "OpenAI model does not support max_tokens; retrying with max_completion_tokens."
                )
                try:
                    response = await self.client.chat.completions.create(
                        **_request_params(include_response_format=True, use_max_completion_tokens=True)
                    )
                    content = response.choices[0].message.content
                    return json.loads(content)
                except Exception as retry_e:
                    logger.error(f"OpenAI JSON generation error (retry): {str(retry_e)}")
                    raise
            logger.error(f"OpenAI JSON generation error: {err_text}")
            raise
    
    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ):
        """Generate streaming response using OpenAI"""
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        def _stream_params(use_max_completion_tokens: bool) -> Dict[str, Any]:
            params = {
                "model": self.model,
                "messages": messages,
                "temperature": kwargs.get("temperature", self.temperature),
                "stream": True,
                **{k: v for k, v in kwargs.items() if k not in ["temperature", "max_tokens"]}
            }
            max_tokens = kwargs.get("max_tokens", self.max_tokens)
            if use_max_completion_tokens:
                params["max_completion_tokens"] = max_tokens
            else:
                params["max_tokens"] = max_tokens
            return params

        try:
            stream = await self.client.chat.completions.create(
                **_stream_params(use_max_completion_tokens=False)
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            err_text = str(e)
            if "max_tokens" in err_text and "max_completion_tokens" in err_text:
                logger.warning(
                    "OpenAI model does not support max_tokens; retrying stream with max_completion_tokens."
                )
                stream = await self.client.chat.completions.create(
                    **_stream_params(use_max_completion_tokens=True)
                )
                async for chunk in stream:
                    if chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
                return
            logger.error(f"OpenAI streaming error: {err_text}")
            raise
    
    async def embed(self, text: str) -> List[float]:
        """Generate embeddings using OpenAI"""
        try:
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=text
            )
            
            return response.data[0].embedding
        
        except Exception as e:
            logger.error(f"OpenAI embedding error: {str(e)}")
            raise
    
    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts using OpenAI"""
        try:
            # OpenAI supports batch embedding (up to 100 texts)
            response = await self.client.embeddings.create(
                model=self.embedding_model,
                input=texts
            )
            
            return [item.embedding for item in response.data]
        
        except Exception as e:
            logger.error(f"OpenAI batch embedding error: {str(e)}")
            raise


class GeminiProvider(BaseLLMProvider):
    """Google Gemini LLM Provider"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "gemini-pro",
        temperature: float = 0.7,
        max_tokens: int = 2000
    ):
        super().__init__(api_key, model, temperature, max_tokens)
        
        # Import Google Generative AI
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self.client = genai.GenerativeModel(model)
            self.genai = genai
        except ImportError:
            logger.error("Google Generative AI package not installed. Run: pip install google-generativeai")
            raise
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """Generate text completion using Gemini"""
        # Combine system prompt with user prompt
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        
        try:
            # Gemini doesn't have native async support, so we run in executor
            response = await asyncio.to_thread(
                self.client.generate_content,
                full_prompt,
                generation_config={
                    "temperature": kwargs.get("temperature", self.temperature),
                    "max_output_tokens": kwargs.get("max_tokens", self.max_tokens),
                }
            )
            
            return response.text
        
        except Exception as e:
            logger.error(f"Gemini generation error: {str(e)}")
            raise
    
    async def generate_json(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate JSON response using Gemini"""
        import json
        
        # Add JSON instruction to prompt
        json_instruction = "\n\nRespond with valid JSON only. No additional text."
        full_prompt = prompt + json_instruction
        
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{full_prompt}"
        
        try:
            response = await asyncio.to_thread(
                self.client.generate_content,
                full_prompt,
                generation_config={
                    "temperature": kwargs.get("temperature", self.temperature),
                    "max_output_tokens": kwargs.get("max_tokens", self.max_tokens),
                }
            )
            
            # Extract JSON from response
            content = response.text.strip()
            
            # Remove markdown code blocks if present
            if content.startswith("```json"):
                content = content[7:]
            elif content.startswith("```"):
                content = content[3:]
            
            if content.endswith("```"):
                content = content[:-3]
            
            return json.loads(content.strip())
        
        except Exception as e:
            logger.error(f"Gemini JSON generation error: {str(e)}")
            raise
    
    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ):
        """Generate streaming response using Gemini"""
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"
        
        try:
            # Gemini streaming
            response = await asyncio.to_thread(
                self.client.generate_content,
                full_prompt,
                generation_config={
                    "temperature": kwargs.get("temperature", self.temperature),
                    "max_output_tokens": kwargs.get("max_tokens", self.max_tokens),
                },
                stream=True
            )
            
            for chunk in response:
                if chunk.text:
                    yield chunk.text
        
        except Exception as e:
            logger.error(f"Gemini streaming error: {str(e)}")
            raise
    
    async def embed(self, text: str) -> List[float]:
        """Generate embeddings using Gemini"""
        try:
            # Use Gemini embedding model
            result = await asyncio.to_thread(
                self.genai.embed_content,
                model="models/embedding-001",
                content=text,
                task_type="retrieval_document"
            )
            
            return result['embedding']
        
        except Exception as e:
            logger.error(f"Gemini embedding error: {str(e)}")
            raise
    
    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts using Gemini"""
        # Gemini doesn't have native batch embedding, so we process sequentially
        embeddings = []
        
        for text in texts:
            embedding = await self.embed(text)
            embeddings.append(embedding)
        
        return embeddings


class LLMProviderFactory:
    """Factory for creating LLM providers"""
    
    @staticmethod
    def create_provider(
        provider_type: str,
        api_key: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> BaseLLMProvider:
        """Create LLM provider based on type"""
        
        if provider_type.lower() == "openai":
            return OpenAIProvider(
                api_key=api_key,
                model=model,
                embedding_model=kwargs.get("embedding_model", "text-embedding-3-small"),
                temperature=temperature,
                max_tokens=max_tokens
            )
        
        elif provider_type.lower() == "gemini":
            return GeminiProvider(
                api_key=api_key,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens
            )
        
        else:
            raise ValueError(f"Unknown provider type: {provider_type}. Supported: 'openai', 'gemini'")
    
    @staticmethod
    def create_from_config(config) -> BaseLLMProvider:
        """Create LLM provider from config"""
        provider_type = config.llm_provider
        
        if provider_type.lower() == "openai":
            return OpenAIProvider(
                api_key=config.openai_api_key,
                model=config.openai_model,
                embedding_model=config.openai_embedding_model,
                temperature=config.openai_temperature,
                max_tokens=config.openai_max_tokens
            )
        
        elif provider_type.lower() == "gemini":
            return GeminiProvider(
                api_key=config.gemini_api_key,
                model=config.gemini_model,
                temperature=config.gemini_temperature,
                max_tokens=config.gemini_max_tokens
            )
        
        else:
            raise ValueError(f"Unknown provider type: {provider_type}. Supported: 'openai', 'gemini'")
