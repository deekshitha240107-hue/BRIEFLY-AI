
import os
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load API key from backend/.env
load_dotenv(Path(__file__).with_name(".env"))

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY was not found in backend/.env")

# Connect to Gemini
client = genai.Client(api_key=API_KEY)

app = FastAPI(
    title="BRIEFLY AI",
    description="AI-powered project requirement clarification",
    version="1.0.0"
)

# Allow React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "https://briefly-ai-five.vercel.app"],

    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Input model
class RefineRequest(BaseModel):
    idea: str
    answers: dict[str, str]
class ProjectRequest(BaseModel):
    idea: str = Field(min_length=10, max_length=5000)


# Output model
class RequirementAnalysis(BaseModel):
    explicit_requirements: list[str]
    inferred_requirements: list[str]
    unclear_requirements: list[str]
    missing_requirements: list[str]
    clarification_questions: list[str]


@app.get("/")
def home():
    return {
        "message": "Welcome to BRIEFLY AI Backend!",
        "status": "Running successfully"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/analyze", response_model=RequirementAnalysis)
def analyze_project(request: ProjectRequest):

    prompt = f"""
    You are BRIEFLY AI, an expert project requirements analyst.

    Carefully analyse the following project description:

    {request.idea}

    Your tasks:

    1. Explicit requirements:
       Identify only requirements directly stated by the user.
       Do not add assumptions.

    2. Inferred requirements:
       Identify reasonable features or needs that may be useful.
       Clearly treat these as suggestions, not confirmed facts.

    3. Unclear requirements:
       Identify statements that are ambiguous or need clarification.

    4. Missing requirements:
       Identify important project information that the user has
       not provided, such as target platform, user roles,
       security, budget, or technical preferences when relevant.

    5. Clarification questions:
        Generate 3 to 5 specific questions based on
        the unclear and missing requirements.
        Questions should help the user clarify their
        project idea.

   Avoid questions that the user has already answered.

    Important rules:
    - Analyse the actual description, not a generic project.
    - Never invent requirements and present them as confirmed.
    - Do not assume every project needs login, payments, or uploads.
    - If a category has no relevant items, return an empty list.
    - Make each item short, specific, and understandable.
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=RequirementAnalysis,
                temperature=0.2
            )
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response")

        result = json.loads(response.text)

        return result

    except Exception as error:
        print("Gemini analysis error:", str(error))
        raise HTTPException(
            status_code=502,
            detail="Unable to analyse the project using Gemini. Please try again."
        )
@app.post("/refine")
def refine_project(request: RefineRequest):

    answers_text = "\n".join(
        [f"Question {key}: {value}" for key, value in request.answers.items()]
    )

    prompt = f"""
    You are BRIEFLY AI, an expert project analyst.

    Original project idea:
    {request.idea}

    User's clarification answers:
    {answers_text}

    Create a refined and detailed project brief using the original idea
    and the user's answers.

    Include:
    1. Project Overview
    2. Objectives
    3. Target Users
    4. Functional Requirements
    5. Non-Functional Requirements
    6. Suggested Technology Stack
    7. Expected Outcome

    Do not invent information. Clearly label suggestions.
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt
        )

        return {
            "refined_brief": response.text
        }

    except Exception as error:
        print("Refinement error:", str(error))
        raise HTTPException(
            status_code=502,
            detail="Unable to generate the refined project brief."
        )