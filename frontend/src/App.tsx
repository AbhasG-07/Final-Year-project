import { Navigate, Route, Routes } from "react-router-dom";
import { AppProvider } from "./services/AppContext";
import { AppLayout } from "./components/AppLayout";
import Dashboard from "./pages/Dashboard";
import NewAnalysis from "./pages/NewAnalysis";
import AnalysisRun from "./pages/AnalysisRun";
import AnalysisDetail from "./pages/AnalysisDetail";
import ClassificationPage from "./pages/ClassificationPage";
import RecommendationsPage from "./pages/RecommendationsPage";
import ReportPage from "./pages/ReportPage";
import OverviewPage from "./pages/OverviewPage";
import HistoryPage from "./pages/HistoryPage";
import SystemPage from "./pages/SystemPage";
import NotFoundPage from "./pages/NotFoundPage";

export default function App() {
  return (
    <AppProvider>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="analyses/new" element={<NewAnalysis />} />
          <Route path="analyses/:id/run" element={<AnalysisRun />} />
          <Route path="analyses/:id" element={<AnalysisDetail />}>
            <Route index element={<Navigate to="classification" replace />} />
            <Route path="classification" element={<ClassificationPage />} />
            <Route path="recommendations" element={<RecommendationsPage />} />
            <Route path="report" element={<ReportPage />} />
            <Route path="overview" element={<OverviewPage />} />
          </Route>
          <Route path="history" element={<HistoryPage />} />
          <Route path="system" element={<SystemPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </AppProvider>
  );
}
