import { Navigate, Route, Routes } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import AppLayout from "./layouts/AppLayout";
import CandidateProfile from "./pages/CandidateProfile";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import Register from "./pages/Register";
import ResumeUpload from "./pages/ResumeUpload";
import JobPreferences from "./pages/JobPreferences";
import Jobs from "./pages/Jobs";
import JobSearch from "./pages/JobSearch";
import RecommendedJobs from "./pages/RecommendedJobs";
import Applications from "./pages/Applications";
import ApplicationReview from "./pages/ApplicationReview";
import Analytics from "./pages/Analytics";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/profile" element={<CandidateProfile />} />
          <Route path="/resume" element={<ResumeUpload />} />
          <Route path="/preferences" element={<JobPreferences />} />
          <Route path="/find-jobs" element={<JobSearch />} />
          <Route path="/jobs" element={<Jobs />} />
          <Route path="/recommendations" element={<RecommendedJobs />} />
          <Route path="/applications" element={<Applications />} />
          <Route path="/applications/prepare/:jobId" element={<ApplicationReview prepare />} />
          <Route path="/applications/:applicationId" element={<ApplicationReview />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
