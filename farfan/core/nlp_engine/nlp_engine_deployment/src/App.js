import React from 'react';
import Dashboard from './components/Dashboard';
import { mockData } from './data/mockData';
import './App.css';

function App() {
  return (
    <div className="App">
      <Dashboard data={mockData.dimensions} />
    </div>
  );
}

export default App;