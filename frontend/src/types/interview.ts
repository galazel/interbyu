export type InterviewStatus = "created" | "in_progress" | "completed" | "abandoned";

export interface InterviewQuestion {
    index: number;
    question: string;
    kind: string;
}

export interface CriterionScore {
    criterion: string;
    weight: number;
    score: number;
    feedback: string;
}

export interface AnswerEvaluation {
    question: string;
    applicant_answer: string;
    criterion_scores: CriterionScore[];
    total_score: number;
    strengths: string[];
    weaknesses: string[];
    suggestions: string[];
    overall_feedback: string;
    passed: boolean;
    /** False when the evaluator was down; the turn is excluded from the score. */
    scored: boolean;
}

export interface TurnFeedback {
    turn_index: number;
    evaluation: AnswerEvaluation;
}

export interface InterviewTurn {
    session_id: string;
    status: InterviewStatus;
    question: InterviewQuestion | null;
    question_audio_text: string | null;
    transcript_of_answer: string | null;
    feedback: TurnFeedback | null;
    answered_count: number;
    total_questions: number;
}

export interface LearningResource {
    step: number;
    goal: string;
    why: string;
    estimated_weeks: number;
}

export interface AggregateCriterionScore {
    criterion: string;
    awarded: number;
    available: number;
    percent: number;
}

export interface InterviewResult {
    session_id: string;
    attempt_number: number;
    status: InterviewStatus;
    overall_score: number;
    technical_score: number | null;
    communication_score: number | null;
    confidence_score: number | null;
    problem_solving_score: number | null;
    strengths: string[];
    weaknesses: string[];
    recommendation: string | null;
    learning_path: LearningResource[];
    criterion_scores: AggregateCriterionScore[];
    turns: TurnFeedback[];
    answered_count: number;
    total_questions: number;
    started_at: string | null;
    ended_at: string | null;
}

export interface InterviewSessionSummary {
    session_id: string;
    job_id: string;
    job_title: string;
    company: string;
    attempt_number: number;
    status: InterviewStatus;
    overall_score: number | null;
    answered_count: number;
    total_questions: number;
    created_at: string;
    ended_at: string | null;
}

export type Difficulty = "easy" | "standard" | "hard";
