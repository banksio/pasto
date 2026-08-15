import json
import logging
import re
import time

import httpx
from fastapi import HTTPException, status

from app.config import settings
from app.schemas.ocr import CalorieResponse, OCRRecipeResponse

logger = logging.getLogger("pasto")


class OpenRouterService:
    @staticmethod
    def _check_api_key():
        if not settings.openrouter_api_key:
            logger.error("OpenRouter API key is missing.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="OpenRouter API Key is not configured. Please set OPENROUTER_API_KEY in the server's .env file.",
            )

    @staticmethod
    def _clean_json_content(raw_content: str) -> str:
        clean = raw_content.strip()
        if clean.startswith("```"):
            match = re.search(r"```(?:json)?\s*(.*?)\s*```", clean, re.DOTALL)
            if match:
                clean = match.group(1)
        return clean

    @classmethod
    async def process_recipe_ocr(cls, image_url: str) -> OCRRecipeResponse:
        cls._check_api_key()

        prompt = (
            "OCR and analyze this recipe image. Extract the following fields as structured JSON:\n"
            "{\n"
            '  "title": "Name of the recipe (string)",\n'
            '  "description": "A short description or summary of the recipe (string or null)",\n'
            '  "prep_time_minutes": prep time in minutes (integer or null),\n'
            '  "cook_time_minutes": cook time in minutes (integer or null),\n'
            '  "servings": number of servings (integer or null),\n'
            '  "ingredients": [\n'
            "    {\n"
            '      "quantity": quantity as float/int/null. Convert fractions to decimals,\n'
            "      \"unit\": \"unit name (e.g. 'g', 'kg', 'ml', 'l', 'tbsp', 'tsp', 'cups', 'pcs', 'pinch', 'oz', 'lbs' or empty string),\"\n"
            '      "name": "ingredient name (string)"\n'
            "    }\n"
            "  ],\n"
            '  "instructions": [\n'
            '    "Step 1 description",\n'
            '    "Step 2 description"\n'
            "  ]\n"
            "}\n\n"
            "Ensure the output matches this schema exactly. Output ONLY the JSON object, do not include markdown blocks or extra explanation."
        )

        headers = {
            "Authorization": f"Bearer {settings.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://pasto.localhost",
            "X-Title": "Pasto Recipes App",
        }

        payload = {
            "model": settings.openrouter_model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ],
                }
            ],
            "response_format": {"type": "json_object"},
        }

        start_time = time.perf_counter()
        logger.info(
            "Querying OpenRouter API for OCR using model: %s", settings.openrouter_model
        )

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=60.0,
                )
                response.raise_for_status()
                result = response.json()
                logger.info(
                    "OpenRouter OCR response returned in %.2fs",
                    time.perf_counter() - start_time,
                )
            except httpx.HTTPStatusError as e:
                err_detail = e.response.text
                try:
                    err_detail = e.response.json()
                except Exception:
                    pass
                logger.error(
                    "OpenRouter API HTTP error %d: %s",
                    e.response.status_code,
                    err_detail,
                )
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"OpenRouter API returned error: {err_detail}",
                )
            except Exception as e:
                logger.error(
                    "Communication with OpenRouter failed: %s", str(e), exc_info=True
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to communicate with OpenRouter: {e!s}",
                )

        try:
            choices = result.get("choices", [])
            if not choices:
                raise ValueError("Response missing choices")
            raw_content = choices[0].get("message", {}).get("content", "")
            cleaned = cls._clean_json_content(raw_content)
            parsed_dict = json.loads(cleaned)
            return OCRRecipeResponse.model_validate(parsed_dict)
        except Exception as e:
            logger.error("Failed to parse OCR response: %s", str(e), exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to parse JSON response from model: {e!s}",
            )

    @classmethod
    async def estimate_calories(
        cls, title: str, ingredients: list[str], servings: int | None
    ) -> CalorieResponse:
        cls._check_api_key()

        if not ingredients:
            return CalorieResponse(calories_per_serving=None)

        servings_num = servings if servings and servings > 0 else 1
        prompt = (
            f"Analyze the following recipe and estimate the calories per serving:\n"
            f"Recipe Title: {title}\n"
            f"Number of Servings: {servings_num}\n"
            f"Ingredients:\n"
        )
        for ing in ingredients:
            prompt += f"- {ing}\n"

        prompt += (
            f"\nEstimate the calorie count of each ingredient, sum them up, divide by the number of servings ({servings_num}), "
            f"and return the estimated calories per serving as an integer.\n"
            f"Output ONLY a valid JSON object in this format:\n"
            f"{{\n"
            f'  "calories_per_serving": 450\n'
            f"}}\n"
            f"Do not include any extra text, code block fences, or explanation. Only return the raw JSON."
        )

        headers = {
            "Authorization": f"Bearer {settings.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://pasto.localhost",
            "X-Title": "Pasto Recipes App",
        }

        payload = {
            "model": settings.openrouter_model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
        }

        start_time = time.perf_counter()
        logger.info("Querying OpenRouter for calorie estimation...")

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=30.0,
                )
                response.raise_for_status()
                result = response.json()
                logger.info(
                    "Calorie estimation returned in %.2fs",
                    time.perf_counter() - start_time,
                )
            except httpx.HTTPStatusError as e:
                err_detail = e.response.text
                try:
                    err_detail = e.response.json()
                except Exception:
                    pass
                logger.error(
                    "Calorie estimation API error %d: %s",
                    e.response.status_code,
                    err_detail,
                )
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"OpenRouter API returned error: {err_detail}",
                )
            except Exception as e:
                logger.error(
                    "Failed to connect to OpenRouter for calories: %s",
                    str(e),
                    exc_info=True,
                )
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to communicate with OpenRouter: {e!s}",
                )

        try:
            choices = result.get("choices", [])
            if not choices:
                raise ValueError("No choices returned")
            raw_content = choices[0].get("message", {}).get("content", "")
            cleaned = cls._clean_json_content(raw_content)
            parsed_dict = json.loads(cleaned)
            return CalorieResponse.model_validate(parsed_dict)
        except Exception as e:
            logger.error("Failed to parse calorie response: %s", str(e))
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to parse calorie estimation response: {e!s}",
            )
