import React from 'react';
import { Activity } from 'lucide-react';

export const App: React.FC = () => {
  return (
    <div style={{ padding: '16px', fontFamily: 'sans-serif' }}>
      <h1>
        <Activity size={24} style={{ verticalAlign: 'middle', marginRight: '8px' }} />
        Tweet Intelligence
      </h1>
      <p>Packet 0 Environment & Model Verification Active</p>
    </div>
  );
};

export default App;
