import {Routes, Route} from "react-router-dom";
import MainPageLayout from "../../frontend/src/layouts/main-page.jsx"
import JobPage from "../../frontend/src/pages/applicant/job-page.tsx";

export function App() {
  return <Routes>
      <Route path="/" element={<MainPageLayout/>} >
        <Route index element={<JobPage/>}/>
      </Route>
  </Routes>
}

export default App
