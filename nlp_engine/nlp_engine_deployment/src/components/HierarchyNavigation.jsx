import React from 'react';
import { ChevronDown, ChevronRight, FileText, BookOpen, CheckSquare, Award } from 'lucide-react';

const HierarchyNavigation = ({ 
  data, 
  onItemSelect, 
  expandedItems = [],
  onToggleExpanded 
}) => {
  const getIcon = (type) => {
    switch (type) {
      case 'dimension': return <BookOpen size={16} />;
      case 'pregunta': return <FileText size={16} />;
      case 'puntoDecalogo': return <CheckSquare size={16} />;
      case 'estandarDNP': return <Award size={16} />;
      default: return <FileText size={16} />;
    }
  };

  const renderHierarchyLevel = (items, type, parentPath = []) => {
    return (
      <div className={`hierarchy-level hierarchy-${type}`}>
        {items.map(item => {
          const currentPath = [...parentPath, item.id];
          const pathKey = currentPath.join('-');
          const isExpanded = expandedItems.includes(pathKey);
          const hasChildren = getChildren(item, type).length > 0;

          return (
            <div key={item.id} className="hierarchy-item">
              <div 
                className="hierarchy-header"
                onClick={() => {
                  onItemSelect(item, type, currentPath);
                  if (hasChildren) {
                    onToggleExpanded(pathKey);
                  }
                }}
              >
                <div className="hierarchy-toggle">
                  {hasChildren && (
                    <>
                      {isExpanded ? (
                        <ChevronDown size={16} />
                      ) : (
                        <ChevronRight size={16} />
                      )}
                    </>
                  )}
                </div>
                
                <div className="hierarchy-content">
                  <div className="hierarchy-icon">
                    {getIcon(type)}
                  </div>
                  <div className="hierarchy-text">
                    <div className="hierarchy-name">
                      {item.name || item.text}
                    </div>
                    {type === 'dimension' && (
                      <div className="hierarchy-meta">
                        {item.preguntas?.length || 0} preguntas
                      </div>
                    )}
                    {type === 'estandarDNP' && (
                      <div className="hierarchy-meta">
                        {item.evidencias?.length || 0} evidencias
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {isExpanded && hasChildren && (
                <div className="hierarchy-children">
                  {renderChildren(item, type, currentPath)}
                </div>
              )}
            </div>
          );
        })}
      </div>
    );
  };

  const getChildren = (item, type) => {
    switch (type) {
      case 'dimension': return item.preguntas || [];
      case 'pregunta': return item.puntosDecalogo || [];
      case 'puntoDecalogo': return item.estandaresDNP || [];
      case 'estandarDNP': return [];
      default: return [];
    }
  };

  const getChildType = (type) => {
    switch (type) {
      case 'dimension': return 'pregunta';
      case 'pregunta': return 'puntoDecalogo';
      case 'puntoDecalogo': return 'estandarDNP';
      default: return null;
    }
  };

  const renderChildren = (item, type, currentPath) => {
    const children = getChildren(item, type);
    const childType = getChildType(type);
    
    if (!children.length || !childType) return null;
    
    return renderHierarchyLevel(children, childType, currentPath);
  };

  return (
    <div className="hierarchy-navigation">
      <div className="hierarchy-header-section">
        <h3>Estructura de Datos</h3>
      </div>
      {renderHierarchyLevel(data, 'dimension')}
    </div>
  );
};

export default HierarchyNavigation;