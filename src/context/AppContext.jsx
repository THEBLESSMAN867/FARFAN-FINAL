import React, { createContext, useContext, useReducer, useCallback } from 'react';

// Initial state for the application
const initialState = {
  // Navigation state
  currentSection: 1,
  navigationHistory: [],
  
  // Form data for all sections
  formData: {
    section1: {},
    section2: {},
    section3: {},
    section4: {},
    section5: {},
    section6: {},
    section7: {},
    section8: {}
  },
  
  // UI state
  ui: {
    isLoading: false,
    errors: {},
    completedSections: new Set(),
    validationErrors: {},
    theme: 'default'
  },
  
  // Dashboard data
  dashboardData: null,
  
  // User preferences
  preferences: {
    autoSave: true,
    showProgressIndicator: true,
    confirmBeforeNavigation: true
  }
};

// Action types
const ActionTypes = {
  // Navigation actions
  SET_CURRENT_SECTION: 'SET_CURRENT_SECTION',
  ADD_TO_NAVIGATION_HISTORY: 'ADD_TO_NAVIGATION_HISTORY',
  GO_BACK_IN_HISTORY: 'GO_BACK_IN_HISTORY',
  
  // Form data actions
  UPDATE_SECTION_DATA: 'UPDATE_SECTION_DATA',
  RESET_SECTION_DATA: 'RESET_SECTION_DATA',
  RESET_ALL_DATA: 'RESET_ALL_DATA',
  
  // UI actions
  SET_LOADING: 'SET_LOADING',
  SET_ERROR: 'SET_ERROR',
  CLEAR_ERROR: 'CLEAR_ERROR',
  MARK_SECTION_COMPLETE: 'MARK_SECTION_COMPLETE',
  UNMARK_SECTION_COMPLETE: 'UNMARK_SECTION_COMPLETE',
  SET_VALIDATION_ERRORS: 'SET_VALIDATION_ERRORS',
  CLEAR_VALIDATION_ERRORS: 'CLEAR_VALIDATION_ERRORS',
  SET_THEME: 'SET_THEME',
  
  // Dashboard actions
  SET_DASHBOARD_DATA: 'SET_DASHBOARD_DATA',
  
  // Preferences actions
  UPDATE_PREFERENCES: 'UPDATE_PREFERENCES'
};

// Reducer function
function appReducer(state, action) {
  switch (action.type) {
    case ActionTypes.SET_CURRENT_SECTION:
      return {
        ...state,
        currentSection: action.payload,
        navigationHistory: [
          ...state.navigationHistory,
          { section: state.currentSection, timestamp: Date.now() }
        ].slice(-10) // Keep last 10 navigation entries
      };
      
    case ActionTypes.ADD_TO_NAVIGATION_HISTORY:
      return {
        ...state,
        navigationHistory: [
          ...state.navigationHistory,
          action.payload
        ].slice(-10)
      };
      
    case ActionTypes.GO_BACK_IN_HISTORY:
      const history = [...state.navigationHistory];
      const previousEntry = history.pop();
      return {
        ...state,
        currentSection: previousEntry?.section || 1,
        navigationHistory: history
      };
      
    case ActionTypes.UPDATE_SECTION_DATA:
      return {
        ...state,
        formData: {
          ...state.formData,
          [action.payload.section]: {
            ...state.formData[action.payload.section],
            ...action.payload.data
          }
        }
      };
      
    case ActionTypes.RESET_SECTION_DATA:
      return {
        ...state,
        formData: {
          ...state.formData,
          [action.payload]: {}
        },
        ui: {
          ...state.ui,
          completedSections: new Set([...state.ui.completedSections].filter(s => s !== action.payload))
        }
      };
      
    case ActionTypes.RESET_ALL_DATA:
      return {
        ...state,
        formData: initialState.formData,
        ui: {
          ...state.ui,
          completedSections: new Set(),
          validationErrors: {},
          errors: {}
        }
      };
      
    case ActionTypes.SET_LOADING:
      return {
        ...state,
        ui: {
          ...state.ui,
          isLoading: action.payload
        }
      };
      
    case ActionTypes.SET_ERROR:
      return {
        ...state,
        ui: {
          ...state.ui,
          errors: {
            ...state.ui.errors,
            [action.payload.key]: action.payload.message
          }
        }
      };
      
    case ActionTypes.CLEAR_ERROR:
      const { [action.payload]: removed, ...remainingErrors } = state.ui.errors;
      return {
        ...state,
        ui: {
          ...state.ui,
          errors: remainingErrors
        }
      };
      
    case ActionTypes.MARK_SECTION_COMPLETE:
      return {
        ...state,
        ui: {
          ...state.ui,
          completedSections: new Set([...state.ui.completedSections, action.payload])
        }
      };
      
    case ActionTypes.UNMARK_SECTION_COMPLETE:
      const newCompleted = new Set(state.ui.completedSections);
      newCompleted.delete(action.payload);
      return {
        ...state,
        ui: {
          ...state.ui,
          completedSections: newCompleted
        }
      };
      
    case ActionTypes.SET_VALIDATION_ERRORS:
      return {
        ...state,
        ui: {
          ...state.ui,
          validationErrors: {
            ...state.ui.validationErrors,
            [action.payload.section]: action.payload.errors
          }
        }
      };
      
    case ActionTypes.CLEAR_VALIDATION_ERRORS:
      const { [action.payload]: removedValidation, ...remainingValidation } = state.ui.validationErrors;
      return {
        ...state,
        ui: {
          ...state.ui,
          validationErrors: remainingValidation
        }
      };
      
    case ActionTypes.SET_THEME:
      return {
        ...state,
        ui: {
          ...state.ui,
          theme: action.payload
        }
      };
      
    case ActionTypes.SET_DASHBOARD_DATA:
      return {
        ...state,
        dashboardData: action.payload
      };
      
    case ActionTypes.UPDATE_PREFERENCES:
      return {
        ...state,
        preferences: {
          ...state.preferences,
          ...action.payload
        }
      };
      
    default:
      return state;
  }
}

// Create context
const AppContext = createContext();

// Context provider component
export const AppProvider = ({ children }) => {
  const [state, dispatch] = useReducer(appReducer, initialState);

  // Action creators
  const actions = {
    // Navigation actions
    setCurrentSection: useCallback((section) => {
      dispatch({ type: ActionTypes.SET_CURRENT_SECTION, payload: section });
    }, []),
    
    goBackInHistory: useCallback(() => {
      dispatch({ type: ActionTypes.GO_BACK_IN_HISTORY });
    }, []),
    
    // Form data actions
    updateSectionData: useCallback((section, data) => {
      dispatch({ 
        type: ActionTypes.UPDATE_SECTION_DATA, 
        payload: { section, data } 
      });
    }, []),
    
    resetSectionData: useCallback((section) => {
      dispatch({ type: ActionTypes.RESET_SECTION_DATA, payload: section });
    }, []),
    
    resetAllData: useCallback(() => {
      dispatch({ type: ActionTypes.RESET_ALL_DATA });
    }, []),
    
    // UI actions
    setLoading: useCallback((loading) => {
      dispatch({ type: ActionTypes.SET_LOADING, payload: loading });
    }, []),
    
    setError: useCallback((key, message) => {
      dispatch({ type: ActionTypes.SET_ERROR, payload: { key, message } });
    }, []),
    
    clearError: useCallback((key) => {
      dispatch({ type: ActionTypes.CLEAR_ERROR, payload: key });
    }, []),
    
    markSectionComplete: useCallback((section) => {
      dispatch({ type: ActionTypes.MARK_SECTION_COMPLETE, payload: section });
    }, []),
    
    unmarkSectionComplete: useCallback((section) => {
      dispatch({ type: ActionTypes.UNMARK_SECTION_COMPLETE, payload: section });
    }, []),
    
    setValidationErrors: useCallback((section, errors) => {
      dispatch({ 
        type: ActionTypes.SET_VALIDATION_ERRORS, 
        payload: { section, errors } 
      });
    }, []),
    
    clearValidationErrors: useCallback((section) => {
      dispatch({ type: ActionTypes.CLEAR_VALIDATION_ERRORS, payload: section });
    }, []),
    
    setTheme: useCallback((theme) => {
      dispatch({ type: ActionTypes.SET_THEME, payload: theme });
    }, []),
    
    // Dashboard actions
    setDashboardData: useCallback((data) => {
      dispatch({ type: ActionTypes.SET_DASHBOARD_DATA, payload: data });
    }, []),
    
    // Preferences actions
    updatePreferences: useCallback((preferences) => {
      dispatch({ type: ActionTypes.UPDATE_PREFERENCES, payload: preferences });
    }, [])
  };

  const value = {
    state,
    actions,
    // Computed values
    getSectionData: useCallback((section) => state.formData[section] || {}, [state.formData]),
    isSectionComplete: useCallback((section) => state.ui.completedSections.has(section), [state.ui.completedSections]),
    getSectionValidationErrors: useCallback((section) => state.ui.validationErrors[section] || {}, [state.ui.validationErrors]),
    getCompletionPercentage: useCallback(() => {
      return (state.ui.completedSections.size / 8) * 100;
    }, [state.ui.completedSections]),
    canNavigateToSection: useCallback((section) => {
      if (section === 1) return true;
      return state.ui.completedSections.has(`section${section - 1}`);
    }, [state.ui.completedSections])
  };

  return (
    <AppContext.Provider value={value}>
      {children}
    </AppContext.Provider>
  );
};

// Custom hook to use the context
export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};

export { ActionTypes };