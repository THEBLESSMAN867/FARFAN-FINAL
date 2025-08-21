-- BigQuery Views for Advanced Policy Document Analysis
-- These views provide structured access to analysis results for qualitative research

-- Performance Evaluation Metrics View
CREATE OR REPLACE VIEW `policy_analysis.performance_evaluation_metrics` AS
SELECT 
  dm.document_id,
  dm.filename,
  dm.institution,
  dm.policy_domain,
  dm.upload_timestamp,
  nar.analysis_timestamp,
  nar.sentiment_score,
  nar.complexity_score,
  nar.institutional_capacity_indicators.governance_strength,
  nar.institutional_capacity_indicators.implementation_clarity,
  nar.institutional_capacity_indicators.stakeholder_engagement,
  pm.processing_time_ms,
  pm.accuracy_score,
  pm.confidence_score,
  pm.resource_utilization.cpu_usage,
  pm.resource_utilization.memory_usage,
  -- Calculate overall performance score
  (nar.sentiment_score * 0.3 + 
   (100 - nar.complexity_score) * 0.2 + 
   nar.institutional_capacity_indicators.governance_strength * 0.25 +
   nar.institutional_capacity_indicators.implementation_clarity * 0.15 +
   nar.institutional_capacity_indicators.stakeholder_engagement * 0.1) AS overall_performance_score
FROM 
  `policy_analysis.document_metadata` dm
LEFT JOIN 
  `policy_analysis.nlp_analysis_results` nar ON dm.document_id = nar.document_id
LEFT JOIN 
  `policy_analysis.performance_metrics` pm ON dm.document_id = pm.document_id
WHERE 
  dm.processing_status = 'completed'
  AND nar.analysis_timestamp IS NOT NULL;

-- Institutional Capacity Assessment View
CREATE OR REPLACE VIEW `policy_analysis.institutional_capacity_assessment` AS
SELECT 
  dm.institution,
  dm.policy_domain,
  COUNT(DISTINCT dm.document_id) as total_documents,
  AVG(nar.institutional_capacity_indicators.governance_strength) as avg_governance_strength,
  AVG(nar.institutional_capacity_indicators.implementation_clarity) as avg_implementation_clarity,
  AVG(nar.institutional_capacity_indicators.stakeholder_engagement) as avg_stakeholder_engagement,
  STDDEV(nar.institutional_capacity_indicators.governance_strength) as governance_strength_variance,
  STDDEV(nar.institutional_capacity_indicators.implementation_clarity) as implementation_clarity_variance,
  STDDEV(nar.institutional_capacity_indicators.stakeholder_engagement) as stakeholder_engagement_variance,
  -- Calculate institutional maturity index
  (AVG(nar.institutional_capacity_indicators.governance_strength) * 0.4 +
   AVG(nar.institutional_capacity_indicators.implementation_clarity) * 0.35 +
   AVG(nar.institutional_capacity_indicators.stakeholder_engagement) * 0.25) as institutional_maturity_index,
  MIN(dm.upload_timestamp) as first_document_date,
  MAX(dm.upload_timestamp) as latest_document_date,
  -- Trend analysis over time
  CORR(UNIX_SECONDS(dm.upload_timestamp), nar.institutional_capacity_indicators.governance_strength) as governance_trend,
  CORR(UNIX_SECONDS(dm.upload_timestamp), nar.institutional_capacity_indicators.implementation_clarity) as implementation_trend,
  CORR(UNIX_SECONDS(dm.upload_timestamp), nar.institutional_capacity_indicators.stakeholder_engagement) as engagement_trend
FROM 
  `policy_analysis.document_metadata` dm
JOIN 
  `policy_analysis.nlp_analysis_results` nar ON dm.document_id = nar.document_id
WHERE 
  dm.processing_status = 'completed'
  AND nar.institutional_capacity_indicators IS NOT NULL
GROUP BY 
  dm.institution, dm.policy_domain
HAVING 
  total_documents >= 3; -- Only include institutions with sufficient data

-- Comparative Analysis Across Institutions
CREATE OR REPLACE VIEW `policy_analysis.comparative_institutional_analysis` AS
WITH institution_metrics AS (
  SELECT 
    dm.institution,
    dm.policy_domain,
    COUNT(DISTINCT dm.document_id) as document_count,
    AVG(nar.sentiment_score) as avg_sentiment,
    AVG(nar.complexity_score) as avg_complexity,
    AVG(nar.institutional_capacity_indicators.governance_strength) as avg_governance,
    AVG(nar.institutional_capacity_indicators.implementation_clarity) as avg_implementation,
    AVG(nar.institutional_capacity_indicators.stakeholder_engagement) as avg_engagement,
    -- Key topics analysis
    ARRAY_AGG(DISTINCT topic.topic IGNORE NULLS ORDER BY topic.confidence DESC LIMIT 5) as top_topics
  FROM 
    `policy_analysis.document_metadata` dm
  JOIN 
    `policy_analysis.nlp_analysis_results` nar ON dm.document_id = nar.document_id,
    UNNEST(nar.topics) as topic
  WHERE 
    dm.processing_status = 'completed'
    AND topic.confidence > 0.7
  GROUP BY 
    dm.institution, dm.policy_domain
)
SELECT 
  im.*,
  -- Percentile rankings within policy domain
  PERCENT_RANK() OVER (PARTITION BY policy_domain ORDER BY avg_governance) as governance_percentile,
  PERCENT_RANK() OVER (PARTITION BY policy_domain ORDER BY avg_implementation) as implementation_percentile,
  PERCENT_RANK() OVER (PARTITION BY policy_domain ORDER BY avg_engagement) as engagement_percentile,
  -- Overall ranking
  PERCENT_RANK() OVER (PARTITION BY policy_domain ORDER BY 
    (avg_governance * 0.4 + avg_implementation * 0.35 + avg_engagement * 0.25)) as overall_percentile,
  -- Comparative flags
  CASE 
    WHEN avg_governance > (SELECT AVG(avg_governance) FROM institution_metrics im2 WHERE im2.policy_domain = im.policy_domain) 
    THEN 'Above Average' 
    ELSE 'Below Average' 
  END as governance_comparison,
  CASE 
    WHEN avg_implementation > (SELECT AVG(avg_implementation) FROM institution_metrics im2 WHERE im2.policy_domain = im.policy_domain) 
    THEN 'Above Average' 
    ELSE 'Below Average' 
  END as implementation_comparison,
  CASE 
    WHEN avg_engagement > (SELECT AVG(avg_engagement) FROM institution_metrics im2 WHERE im2.policy_domain = im.policy_domain) 
    THEN 'Above Average' 
    ELSE 'Below Average' 
  END as engagement_comparison
FROM 
  institution_metrics im
WHERE 
  document_count >= 5; -- Only include institutions with sufficient documents

-- Time Series Analysis for Trend Detection
CREATE OR REPLACE VIEW `policy_analysis.time_series_analysis` AS
SELECT 
  DATE_TRUNC(dm.upload_timestamp, MONTH) as analysis_month,
  dm.institution,
  dm.policy_domain,
  COUNT(DISTINCT dm.document_id) as monthly_document_count,
  AVG(nar.sentiment_score) as avg_monthly_sentiment,
  AVG(nar.complexity_score) as avg_monthly_complexity,
  AVG(nar.institutional_capacity_indicators.governance_strength) as avg_monthly_governance,
  AVG(nar.institutional_capacity_indicators.implementation_clarity) as avg_monthly_implementation,
  AVG(nar.institutional_capacity_indicators.stakeholder_engagement) as avg_monthly_engagement,
  -- Month-over-month changes
  LAG(AVG(nar.sentiment_score)) OVER (
    PARTITION BY dm.institution, dm.policy_domain 
    ORDER BY DATE_TRUNC(dm.upload_timestamp, MONTH)
  ) as prev_month_sentiment,
  LAG(AVG(nar.institutional_capacity_indicators.governance_strength)) OVER (
    PARTITION BY dm.institution, dm.policy_domain 
    ORDER BY DATE_TRUNC(dm.upload_timestamp, MONTH)
  ) as prev_month_governance,
  -- Calculate percentage changes
  SAFE_DIVIDE(
    AVG(nar.sentiment_score) - LAG(AVG(nar.sentiment_score)) OVER (
      PARTITION BY dm.institution, dm.policy_domain 
      ORDER BY DATE_TRUNC(dm.upload_timestamp, MONTH)
    ),
    LAG(AVG(nar.sentiment_score)) OVER (
      PARTITION BY dm.institution, dm.policy_domain 
      ORDER BY DATE_TRUNC(dm.upload_timestamp, MONTH)
    )
  ) * 100 as sentiment_change_pct,
  SAFE_DIVIDE(
    AVG(nar.institutional_capacity_indicators.governance_strength) - LAG(AVG(nar.institutional_capacity_indicators.governance_strength)) OVER (
      PARTITION BY dm.institution, dm.policy_domain 
      ORDER BY DATE_TRUNC(dm.upload_timestamp, MONTH)
    ),
    LAG(AVG(nar.institutional_capacity_indicators.governance_strength)) OVER (
      PARTITION BY dm.institution, dm.policy_domain 
      ORDER BY DATE_TRUNC(dm.upload_timestamp, MONTH)
    )
  ) * 100 as governance_change_pct
FROM 
  `policy_analysis.document_metadata` dm
JOIN 
  `policy_analysis.nlp_analysis_results` nar ON dm.document_id = nar.document_id
WHERE 
  dm.processing_status = 'completed'
  AND nar.institutional_capacity_indicators IS NOT NULL
GROUP BY 
  analysis_month, dm.institution, dm.policy_domain
HAVING 
  monthly_document_count >= 2; -- Only months with sufficient data

-- Entity Co-occurrence Analysis
CREATE OR REPLACE VIEW `policy_analysis.entity_cooccurrence_analysis` AS
WITH entity_pairs AS (
  SELECT 
    dm.institution,
    dm.policy_domain,
    e1.entity as entity_1,
    e1.type as entity_1_type,
    e2.entity as entity_2,
    e2.type as entity_2_type,
    COUNT(DISTINCT dm.document_id) as cooccurrence_count,
    AVG(e1.salience + e2.salience) as avg_combined_salience
  FROM 
    `policy_analysis.document_metadata` dm
  JOIN 
    `policy_analysis.nlp_analysis_results` nar ON dm.document_id = nar.document_id,
    UNNEST(nar.key_entities) as e1,
    UNNEST(nar.key_entities) as e2
  WHERE 
    dm.processing_status = 'completed'
    AND e1.entity < e2.entity -- Avoid duplicate pairs
    AND e1.salience > 0.1 AND e2.salience > 0.1
  GROUP BY 
    dm.institution, dm.policy_domain, e1.entity, e1.type, e2.entity, e2.type
  HAVING 
    cooccurrence_count >= 3
)
SELECT 
  *,
  PERCENT_RANK() OVER (
    PARTITION BY institution, policy_domain 
    ORDER BY cooccurrence_count
  ) as cooccurrence_percentile,
  PERCENT_RANK() OVER (
    PARTITION BY institution, policy_domain 
    ORDER BY avg_combined_salience
  ) as salience_percentile
FROM 
  entity_pairs
ORDER BY 
  institution, policy_domain, cooccurrence_count DESC;

-- Document Similarity and Clustering Analysis
CREATE OR REPLACE VIEW `policy_analysis.document_similarity_analysis` AS
WITH document_features AS (
  SELECT 
    dm.document_id,
    dm.institution,
    dm.policy_domain,
    dm.filename,
    nar.sentiment_score,
    nar.complexity_score,
    nar.institutional_capacity_indicators.governance_strength,
    nar.institutional_capacity_indicators.implementation_clarity,
    nar.institutional_capacity_indicators.stakeholder_engagement,
    -- Create feature vectors for similarity calculation
    [nar.sentiment_score, nar.complexity_score, 
     nar.institutional_capacity_indicators.governance_strength,
     nar.institutional_capacity_indicators.implementation_clarity,
     nar.institutional_capacity_indicators.stakeholder_engagement] as feature_vector
  FROM 
    `policy_analysis.document_metadata` dm
  JOIN 
    `policy_analysis.nlp_analysis_results` nar ON dm.document_id = nar.document_id
  WHERE 
    dm.processing_status = 'completed'
    AND nar.institutional_capacity_indicators IS NOT NULL
)
SELECT 
  d1.document_id as document_1,
  d1.filename as filename_1,
  d1.institution as institution_1,
  d2.document_id as document_2,
  d2.filename as filename_2,
  d2.institution as institution_2,
  d1.policy_domain,
  -- Calculate cosine similarity between feature vectors
  ML.COSINE_SIMILARITY(d1.feature_vector, d2.feature_vector) as similarity_score,
  -- Calculate individual metric differences
  ABS(d1.sentiment_score - d2.sentiment_score) as sentiment_diff,
  ABS(d1.complexity_score - d2.complexity_score) as complexity_diff,
  ABS(d1.governance_strength - d2.governance_strength) as governance_diff,
  ABS(d1.implementation_clarity - d2.implementation_clarity) as implementation_diff,
  ABS(d1.stakeholder_engagement - d2.stakeholder_engagement) as engagement_diff
FROM 
  document_features d1
JOIN 
  document_features d2 ON d1.policy_domain = d2.policy_domain
WHERE 
  d1.document_id < d2.document_id -- Avoid duplicate pairs
  AND ML.COSINE_SIMILARITY(d1.feature_vector, d2.feature_vector) > 0.7 -- Only similar documents
ORDER BY 
  similarity_score DESC;

-- System Performance and Quality Metrics
CREATE OR REPLACE VIEW `policy_analysis.system_performance_summary` AS
SELECT 
  DATE(pm.metric_timestamp) as analysis_date,
  pm.model_version,
  COUNT(DISTINCT pm.document_id) as documents_processed,
  AVG(pm.processing_time_ms) as avg_processing_time_ms,
  STDDEV(pm.processing_time_ms) as processing_time_stddev,
  AVG(pm.accuracy_score) as avg_accuracy,
  AVG(pm.confidence_score) as avg_confidence,
  AVG(pm.resource_utilization.cpu_usage) as avg_cpu_usage,
  AVG(pm.resource_utilization.memory_usage) as avg_memory_usage,
  -- Quality metrics
  COUNT(CASE WHEN pm.accuracy_score >= 0.9 THEN 1 END) / COUNT(*) * 100 as high_accuracy_rate,
  COUNT(CASE WHEN pm.confidence_score >= 0.8 THEN 1 END) / COUNT(*) * 100 as high_confidence_rate,
  COUNT(CASE WHEN pm.processing_time_ms <= 5000 THEN 1 END) / COUNT(*) * 100 as fast_processing_rate,
  -- Efficiency score
  (AVG(pm.accuracy_score) * AVG(pm.confidence_score)) / (AVG(pm.processing_time_ms) / 1000) as efficiency_score
FROM 
  `policy_analysis.performance_metrics` pm
WHERE 
  pm.accuracy_score IS NOT NULL
  AND pm.confidence_score IS NOT NULL
GROUP BY 
  analysis_date, pm.model_version
ORDER BY 
  analysis_date DESC, pm.model_version;