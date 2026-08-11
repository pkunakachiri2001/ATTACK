import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from './components/layout/Layout';
import { Dashboard } from './pages/Dashboard';
import { EdgeNodes } from './pages/EdgeNodes';
import { SecurityCenter } from './pages/SecurityCenter';
import { Federation } from './pages/Federation';
import { Settings } from './pages/Settings';

function App() {
  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/nodes" element={<EdgeNodes />} />
          <Route path="/security" element={<SecurityCenter />} />
          <Route path="/federation" element={<Federation />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </Layout>
    </Router>
  );
}

export default App;
