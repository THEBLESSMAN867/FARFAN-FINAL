import sys
sys.path.insert(0, 'src')

def test_engines():
    """Minimal test of the feedback engines"""
    try:
        # Test AdaptiveScoringEngine
        from adaptive_scoring_engine import AdaptiveScoringEngine
        
        engine = AdaptiveScoringEngine()
        print('✓ AdaptiveScoringEngine created successfully')
        
        # Test data
        pdt_analysis = {
            'document_structure': {'total_words': 8500, 'section_count': 12},
            'semantic_analysis': {'coherence_score': 0.75, 'concept_count': 85},
            'pdt_specific_content': {'productos_mentioned': 8, 'has_baseline': True},
            'evidence_analysis': {'evidence_count': 15, 'average_quality': 0.68},
            'contextual_factors': {'territorial_level': 'municipal', 'sector': 'salud'}
        }
        
        output = engine.generate_feedback_output(pdt_analysis)
        print(f'✓ Generated {len(output.predicted_scores)} predictions')
        print(f'✓ Generated {len(output.feature_importance)} feature importances')
        
        # Test IntelligentRecommendationEngine
        from intelligent_recommendation_engine import IntelligentRecommendationEngine
        
        rec_engine = IntelligentRecommendationEngine()
        print('✓ IntelligentRecommendationEngine created successfully')
        
        predicted_scores = {'global': 0.75, 'dimension:DE1': 0.80}
        actual_scores = {'global': 0.60, 'dimension:DE1': 0.70}
        context = {'document_type': 'pdt_municipal'}
        
        rec_output = rec_engine.generate_recommendation_output(
            predicted_scores, actual_scores, context
        )
        
        print(f'✓ Generated {len(rec_output.recommendations)} recommendations')
        print(f'✓ Analyzed {len(rec_output.performance_gaps)} performance gaps')
        
        # Test ContinuousAnalyticalCalibration
        from continuous_analytical_calibration import ContinuousAnalyticalCalibration
        
        calibration = ContinuousAnalyticalCalibration("test_data/minimal_test")
        print('✓ ContinuousAnalyticalCalibration created successfully')
        
        events = calibration.integrate_feedback_outputs(output, rec_output)
        print(f'✓ Applied {len(events)} calibration events')
        
        params = calibration.get_active_parameters()
        print(f'✓ Retrieved active parameters version: {params.calibration_version}')
        
        # Cleanup
        import shutil
        from pathlib import Path
        shutil.rmtree(Path("test_data"), ignore_errors=True)
        
        print('\n🎉 ALL MINIMAL TESTS PASSED!')
        return True
        
    except Exception as e:
        print(f'✗ Error: {e}')
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_engines()
    print(f'\nResult: {"SUCCESS" if success else "FAILED"}')