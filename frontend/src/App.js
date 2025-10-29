import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import AutopilotDashboard from "@/components/AutopilotDashboard";

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<AutopilotDashboard />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}

export default App;
