import { Routes, Route } from "react-router-dom";
import { Layout } from "./components/layout/Layout";
import Dashboard from "./pages/Dashboard";
import DigitalTwin from "./pages/DigitalTwin";
import CropRecommendation from "./pages/CropRecommendation";
import DiseaseDiagnosis from "./pages/DiseaseDiagnosis";
import Weather from "./pages/Weather";
import Irrigation from "./pages/Irrigation";
import Yield from "./pages/Yield";
import Fertilizer from "./pages/Fertilizer";
import Profit from "./pages/Profit";
import Market from "./pages/Market";
import Schemes from "./pages/Schemes";
import Sustainability from "./pages/Sustainability";
import Assistant from "./pages/Assistant";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/twin" element={<DigitalTwin />} />
        <Route path="/crop" element={<CropRecommendation />} />
        <Route path="/disease" element={<DiseaseDiagnosis />} />
        <Route path="/weather" element={<Weather />} />
        <Route path="/irrigation" element={<Irrigation />} />
        <Route path="/yield" element={<Yield />} />
        <Route path="/fertilizer" element={<Fertilizer />} />
        <Route path="/profit" element={<Profit />} />
        <Route path="/market" element={<Market />} />
        <Route path="/schemes" element={<Schemes />} />
        <Route path="/sustainability" element={<Sustainability />} />
        <Route path="/assistant" element={<Assistant />} />
        <Route path="*" element={<Dashboard />} />
      </Route>
    </Routes>
  );
}
