from faster_whisper import WhisperModel
from app.graphs.interview.interview_state import InterviewState

# Initialize Whisper once
whisper_model = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)

def applicant_speech(state: InterviewState):
    """
    Handles applicant audio input.

    In production:
    - Receive audio from frontend microphone
    - Save temporarily
    - Store the path in state
    """

    audio_path = state["applicant_audio_path"]

    return {
        "audio_path": audio_path
    }


def speech_to_text(state: InterviewState):
    """
    Converts applicant speech into text using Whisper.
    """

    audio_path = state["audio_path"]

    segments, info = whisper_model.transcribe(
        audio_path
    )

    transcript = ""

    for segment in segments:
        transcript += segment.text


    return {
        "current_answer": transcript.strip()
    }