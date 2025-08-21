import React from 'react';
import { ChevronRight, Home } from 'lucide-react';

const BreadcrumbNavigation = ({ breadcrumbs, onNavigate }) => {
  return (
    <nav className="breadcrumb-nav">
      <div className="breadcrumb-container">
        <button 
          className="breadcrumb-item breadcrumb-home"
          onClick={() => onNavigate([])}
        >
          <Home size={16} />
          <span>Dashboard</span>
        </button>
        
        {breadcrumbs.map((crumb, index) => (
          <React.Fragment key={crumb.id}>
            <ChevronRight size={16} className="breadcrumb-separator" />
            <button
              className={`breadcrumb-item ${index === breadcrumbs.length - 1 ? 'active' : ''}`}
              onClick={() => onNavigate(breadcrumbs.slice(0, index + 1))}
            >
              {crumb.name}
            </button>
          </React.Fragment>
        ))}
      </div>
    </nav>
  );
};

export default BreadcrumbNavigation;