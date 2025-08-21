import React from 'react';
import { AppProvider } from './context/AppContext';
import MainApplication from './components/MainApplication';
import './App.css';

function App() {
  return (
    <AppProvider>
      <div className="App">
        <MainApplication />
      </div>
    </AppProvider>
  );
}

export default App;