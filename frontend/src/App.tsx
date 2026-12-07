import { BrowserRouter, Route, Routes } from "react-router-dom";
import { InstitutionSelectorPage } from "./pages/InstitutionSelectorPage";
import { CampusHomePage } from "./pages/CampusHomePage";
import { ExplorePage } from "./pages/ExplorePage";
import { PlaceDetailPage } from "./pages/PlaceDetailPage";
import { DirectionsPage } from "./pages/DirectionsPage";
import { AdminPage } from "./pages/AdminPage";
import { AboutPage } from "./pages/AboutPage";
import { NotFoundPage } from "./pages/NotFoundPage";

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<InstitutionSelectorPage />} />
      <Route path="/campus/:campusId" element={<CampusHomePage />} />
      <Route path="/campus/:campusId/explore" element={<ExplorePage />} />
      <Route path="/campus/:campusId/places/:locationId" element={<PlaceDetailPage />} />
      <Route path="/campus/:campusId/directions" element={<DirectionsPage />} />
      <Route path="/admin" element={<AdminPage />} />
      <Route path="/about" element={<AboutPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
