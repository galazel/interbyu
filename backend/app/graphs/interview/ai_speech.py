from pathlib import Path
from uuid import uuid4

import soundfile as sf
from kokoro import KPipeline
from faster_whisper import WhisperModel

from langgraph.types import interrupt

from app.agents.interviewer import interview_agent
from app.graphs.interview.interview_state import InterviewState


# Initialize models once

tts_pipeline = KPipeline(
    lang_code="a"
)


whisper_model = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)



def interview(state: InterviewState):
    """
    AI interviewer generates response.
    """

    result = interview_agent.invoke(
        {
            "messages": state["messages"]
        }
    )

    response = result["messages"][-1]


    return {
        "messages": [response],
        "current_response": response.content
    }



def text_to_speech(state: InterviewState):
    """
    Convert AI response into audio using Kokoro.
    """

    text = state["current_response"]

    output_dir = Path("generated_audio")
    output_dir.mkdir(exist_ok=True)

    audio_file = output_dir / f"{uuid4()}.wav"


    generator = tts_pipeline(
        text,
        voice="af_bella"
    )


    audio = []

    for _, _, chunk in generator:
        audio.extend(chunk)


    sf.write(
        file=audio_file,
        data=audio,
        samplerate=24000
    )


    return {
        "speech_text": text,
        "audio_path": str(audio_file)
    }



def wait_for_applicant(state: InterviewState):
    """
    Pause graph execution until applicant responds.
    """

    applicant_response = interrupt(
        {
            "message": "Waiting for applicant response",
            "audio_path": state["audio_path"]
        }
    )


    return {
        "applicant_audio_path": applicant_response
    }

def should_continue(state: InterviewState):

    current_index = state["current_question_index"]

    total_questions = len(
        state["questions"].questions
    )


    if current_index < total_questions:
        return "continue"

    return "finish"