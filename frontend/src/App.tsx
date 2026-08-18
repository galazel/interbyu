import { Route, Routes } from "react-router-dom";
import MainPageLayout from "@/layouts/main-page";
import JobPage from "@/pages/applicant/job-page";
import PracticePage from "@/pages/applicant/practice-page";
import ScreeningResultPage from "@/pages/applicant/screening-result-page";
import InterviewSetupPage from "@/pages/applicant/interview-setup-page";
import InterviewPage from "@/pages/applicant/interview-page";
import InterviewResultPage from "@/pages/applicant/interview-result-page";
import LoginPage from "@/pages/login-page";
import RegisterPage from "@/pages/register-page";
import SavedJobsPage from "@/pages/saved-jobs-page";
import InterviewHistoryPage from "@/pages/interview-history-page";

export function App() {
    return (
        <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/" element={<MainPageLayout />}>
                <Route index element={<JobPage />} />
                <Route path="saved" element={<SavedJobsPage />} />
                <Route path="interviews" element={<InterviewHistoryPage />} />
                <Route path="practice/:jobId" element={<PracticePage />} />
                <Route path="practice/:jobId/result" element={<ScreeningResultPage />} />
                <Route path="practice/:jobId/interview" element={<InterviewSetupPage />} />
                <Route path="interview/:sessionId" element={<InterviewPage />} />
                <Route path="interview/:sessionId/result" element={<InterviewResultPage />} />
            </Route>
        </Routes>
    );
}

export default App;
