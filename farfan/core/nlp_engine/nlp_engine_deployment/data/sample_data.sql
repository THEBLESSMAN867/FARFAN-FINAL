-- Sample data for Multi-Criteria Analysis Dashboard
-- This creates the database schema and inserts sample data for development

-- Create tables
CREATE TABLE IF NOT EXISTS plans_metadata (
    plan_id TEXT PRIMARY KEY,
    plan_name TEXT NOT NULL,
    description TEXT,
    created_date DATE,
    modified_date DATE,
    status TEXT,
    total_score REAL,
    rank_position INTEGER
);

CREATE TABLE IF NOT EXISTS multi_criteria_scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id TEXT,
    criterion_name TEXT,
    score REAL,
    weight REAL,
    normalized_score REAL,
    category TEXT,
    FOREIGN KEY (plan_id) REFERENCES plans_metadata(plan_id)
);

CREATE TABLE IF NOT EXISTS evidence (
    evidence_id TEXT PRIMARY KEY,
    plan_id TEXT,
    evidence_type TEXT,
    source_type TEXT,
    confidence_level REAL,
    relevance_score REAL,
    created_date DATE,
    summary TEXT,
    metadata TEXT, -- JSON as text for SQLite compatibility
    FOREIGN KEY (plan_id) REFERENCES plans_metadata(plan_id)
);

-- Insert sample plans
INSERT OR REPLACE INTO plans_metadata VALUES
('PLAN_001', 'Urban Development Plan A', 'Comprehensive urban development focusing on residential areas', '2024-01-15', '2024-01-20', 'Active', 0.78, 1),
('PLAN_002', 'Green Infrastructure Plan', 'Sustainable infrastructure with emphasis on environmental impact', '2024-01-16', '2024-01-22', 'Active', 0.75, 2),
('PLAN_003', 'Commercial District Expansion', 'Expansion of commercial activities in downtown area', '2024-01-17', '2024-01-23', 'Active', 0.72, 3),
('PLAN_004', 'Transportation Hub Development', 'Multi-modal transportation center development', '2024-01-18', '2024-01-24', 'Under Review', 0.69, 4),
('PLAN_005', 'Mixed-Use Community Center', 'Community-focused mixed-use development', '2024-01-19', '2024-01-25', 'Active', 0.65, 5);

-- Insert sample multi-criteria scores
INSERT OR REPLACE INTO multi_criteria_scores (plan_id, criterion_name, score, weight, normalized_score, category) VALUES
-- Plan A scores
('PLAN_001', 'Economic Impact', 85, 0.25, 0.85, 'Economic'),
('PLAN_001', 'Environmental Sustainability', 75, 0.20, 0.75, 'Environmental'),
('PLAN_001', 'Social Benefits', 80, 0.20, 0.80, 'Social'),
('PLAN_001', 'Technical Feasibility', 90, 0.15, 0.90, 'Technical'),
('PLAN_001', 'Implementation Cost', 70, 0.20, 0.70, 'Economic'),

-- Green Infrastructure Plan scores
('PLAN_002', 'Economic Impact', 70, 0.25, 0.70, 'Economic'),
('PLAN_002', 'Environmental Sustainability', 95, 0.20, 0.95, 'Environmental'),
('PLAN_002', 'Social Benefits', 75, 0.20, 0.75, 'Social'),
('PLAN_002', 'Technical Feasibility', 80, 0.15, 0.80, 'Technical'),
('PLAN_002', 'Implementation Cost', 60, 0.20, 0.60, 'Economic'),

-- Commercial District scores
('PLAN_003', 'Economic Impact', 90, 0.25, 0.90, 'Economic'),
('PLAN_003', 'Environmental Sustainability', 55, 0.20, 0.55, 'Environmental'),
('PLAN_003', 'Social Benefits', 70, 0.20, 0.70, 'Social'),
('PLAN_003', 'Technical Feasibility', 85, 0.15, 0.85, 'Technical'),
('PLAN_003', 'Implementation Cost', 80, 0.20, 0.80, 'Economic'),

-- Transportation Hub scores
('PLAN_004', 'Economic Impact', 75, 0.25, 0.75, 'Economic'),
('PLAN_004', 'Environmental Sustainability', 65, 0.20, 0.65, 'Environmental'),
('PLAN_004', 'Social Benefits', 85, 0.20, 0.85, 'Social'),
('PLAN_004', 'Technical Feasibility', 70, 0.15, 0.70, 'Technical'),
('PLAN_004', 'Implementation Cost', 50, 0.20, 0.50, 'Economic'),

-- Mixed-Use Community scores
('PLAN_005', 'Economic Impact', 60, 0.25, 0.60, 'Economic'),
('PLAN_005', 'Environmental Sustainability', 80, 0.20, 0.80, 'Environmental'),
('PLAN_005', 'Social Benefits', 90, 0.20, 0.90, 'Social'),
('PLAN_005', 'Technical Feasibility', 65, 0.15, 0.65, 'Technical'),
('PLAN_005', 'Implementation Cost', 75, 0.20, 0.75, 'Economic');

-- Insert sample evidence data
INSERT OR REPLACE INTO evidence VALUES
('EVD_001', 'PLAN_001', 'Economic Analysis', 'Financial Report', 0.9, 0.85, '2024-01-20', 'Detailed economic impact analysis showing positive ROI', '{"source": "City Economic Department", "methodology": "NPV Analysis"}'),
('EVD_002', 'PLAN_001', 'Environmental Impact', 'Environmental Assessment', 0.8, 0.75, '2024-01-21', 'Environmental impact assessment with mitigation measures', '{"source": "Environmental Consultancy", "scope": "Full EIA"}'),
('EVD_003', 'PLAN_001', 'Community Feedback', 'Public Survey', 0.7, 0.80, '2024-01-22', 'Community survey results showing 78% approval', '{"sample_size": 500, "methodology": "Random sampling"}'),

('EVD_004', 'PLAN_002', 'Sustainability Metrics', 'Technical Report', 0.95, 0.90, '2024-01-20', 'Comprehensive sustainability analysis with carbon footprint reduction', '{"certification": "LEED Gold", "carbon_reduction": "45%"}'),
('EVD_005', 'PLAN_002', 'Cost Analysis', 'Financial Report', 0.75, 0.70, '2024-01-21', 'Long-term cost analysis including maintenance and operational costs', '{"lifecycle_years": 30, "methodology": "LCC Analysis"}'),
('EVD_006', 'PLAN_002', 'Biodiversity Impact', 'Scientific Study', 0.85, 0.95, '2024-01-22', 'Biodiversity impact study showing positive effects on local ecosystem', '{"species_studied": 25, "habitat_improvement": "35%"}'),

('EVD_007', 'PLAN_003', 'Market Research', 'Market Analysis', 0.85, 0.90, '2024-01-23', 'Market research indicating strong demand for commercial space', '{"market_growth": "12%", "occupancy_projection": "95%"}'),
('EVD_008', 'PLAN_003', 'Traffic Impact', 'Traffic Study', 0.80, 0.75, '2024-01-24', 'Traffic impact analysis with proposed mitigation measures', '{"peak_hour_increase": "15%", "mitigation_cost": "$2M"}'),
('EVD_009', 'PLAN_003', 'Infrastructure Load', 'Technical Assessment', 0.75, 0.80, '2024-01-25', 'Infrastructure capacity assessment showing adequate utilities', '{"capacity_utilization": "70%", "upgrade_needed": false}'),

('EVD_010', 'PLAN_004', 'Transit Ridership', 'Transportation Study', 0.90, 0.85, '2024-01-26', 'Ridership projection analysis showing significant usage', '{"daily_ridership": 15000, "peak_hour_volume": 2500}'),
('EVD_011', 'PLAN_004', 'Construction Feasibility', 'Engineering Report', 0.70, 0.80, '2024-01-27', 'Engineering feasibility study with identified challenges', '{"complexity_rating": "High", "timeline_months": 36}'),
('EVD_012', 'PLAN_004', 'Land Acquisition', 'Legal Assessment', 0.60, 0.70, '2024-01-28', 'Land acquisition analysis showing moderate complexity', '{"parcels_required": 12, "acquisition_difficulty": "Moderate"}'),

('EVD_013', 'PLAN_005', 'Community Needs', 'Social Impact Study', 0.85, 0.90, '2024-01-29', 'Community needs assessment showing strong alignment', '{"needs_met": "85%", "community_support": "92%"}'),
('EVD_014', 'PLAN_005', 'Financial Viability', 'Financial Analysis', 0.75, 0.65, '2024-01-30', 'Financial viability study with moderate revenue projections', '{"break_even_years": 8, "irr": "12%"}'),
('EVD_015', 'PLAN_005', 'Design Approval', 'Regulatory Review', 0.80, 0.75, '2024-01-31', 'Design review showing compliance with zoning requirements', '{"compliance_rating": "Full", "permit_timeline": "4 months"}')