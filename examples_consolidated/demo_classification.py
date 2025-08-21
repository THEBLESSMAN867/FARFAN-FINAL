"""
Demo script showing the evidence classification system in action.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models.evidence import Evidence, EvidenceQuestion, EvidenceDimension
from src.classification.classifier import EvidenceClassifier
from src.classification.repository import EvidenceRepository


def main():
    """Demonstrate the classification system."""
    print("=== Evidence Classification System Demo ===\n")
    
    # Initialize the system
    classifier = EvidenceClassifier()
    repository = EvidenceRepository("demo_data.json")
    
    # Register some questions
    questions = [
        EvidenceQuestion(
            id="fin_revenue",
            category="financial",
            text="What is the impact on revenue and profitability?",
            dimension=EvidenceDimension.FINANCIAL,
            priority=1,
            tags=["revenue", "profit", "financial", "impact"]
        ),
        EvidenceQuestion(
            id="risk_security",
            category="risk_management", 
            text="What security risks and vulnerabilities exist?",
            dimension=EvidenceDimension.RISK_MANAGEMENT,
            priority=1,
            tags=["security", "risk", "vulnerability", "threat"]
        ),
        EvidenceQuestion(
            id="sust_environment",
            category="sustainability",
            text="What is the environmental and sustainability impact?",
            dimension=EvidenceDimension.SUSTAINABILITY,
            priority=2,
            tags=["environment", "sustainability", "carbon", "green"]
        ),
        EvidenceQuestion(
            id="innov_technology",
            category="innovation",
            text="How does this drive innovation and technology advancement?", 
            dimension=EvidenceDimension.INNOVATION,
            priority=2,
            tags=["innovation", "technology", "digital", "AI"]
        )
    ]
    
    for question in questions:
        classifier.register_question(question)
        repository.add_question(question)
    
    print(f"Registered {len(questions)} questions\n")
    
    # Create sample evidence
    evidence_samples = [
        Evidence(
            id="evidence_001",
            title="Q4 Financial Performance Review",
            content="Fourth quarter revenue reached $125 million, representing a 23% increase year-over-year. Operating profit margins improved to 18.5% due to enhanced operational efficiency and cost management initiatives. The financial performance exceeded all quarterly targets and demonstrates strong fiscal health.",
            source="CFO Quarterly Report",
            evidence_type="financial_report"
        ),
        Evidence(
            id="evidence_002",
            title="Cybersecurity Assessment Results", 
            content="The comprehensive security audit identified several critical vulnerabilities in our authentication systems and data protection protocols. Risk assessment shows high probability of potential security breaches. Immediate mitigation strategies are required including system patches, enhanced monitoring, and staff training.",
            source="Security Operations Center",
            evidence_type="security_audit"
        ),
        Evidence(
            id="evidence_003",
            title="Carbon Neutrality Initiative Progress",
            content="Our sustainability program achieved a 30% reduction in carbon emissions through renewable energy adoption and efficiency improvements. Environmental impact assessment confirms we are on track to meet 2030 carbon neutrality goals. The green technology investments demonstrate our commitment to sustainable business practices.",
            source="ESG Sustainability Report",
            evidence_type="sustainability_report"
        ),
        Evidence(
            id="evidence_004",
            title="AI-Driven Innovation Strategy",
            content="Investment in artificial intelligence and machine learning technologies will drive digital transformation across all business units. Innovation initiatives include automated workflow optimization, predictive analytics for strategic planning, and enhanced customer experience through intelligent systems. Technology advancement positions us as industry leaders.",
            source="Chief Technology Officer",
            evidence_type="strategy_document"
        ),
        Evidence(
            id="evidence_005",
            title="Board Governance Framework Update",
            content="The board of directors approved enhanced governance policies ensuring greater transparency, accountability, and stakeholder engagement. New oversight mechanisms provide robust risk management and strategic guidance. Leadership excellence and ethical conduct standards have been strengthened across all organizational levels.",
            source="Board of Directors",
            evidence_type="governance_policy"
        )
    ]
    
    print("=== Classifying Evidence ===\n")
    
    # Classify and store evidence
    for evidence in evidence_samples:
        print(f"Processing: {evidence.title}")
        
        # Classify the evidence
        classification = classifier.classify_evidence(evidence)
        evidence.update_classification(classification)
        
        # Add to repository
        repository.add_evidence(evidence)
        
        # Display classification results
        print(f"  Dimensions: {[d.value for d in classification.dimensions]}")
        print(f"  Questions: {classification.questions}")
        print(f"  Decalogue Points: {[dp.value for dp in classification.decalogue_points]}")
        print(f"  DNP Standards: {[dns.value for dns in classification.dnp_standards]}")
        print(f"  Confidence Score: {classification.confidence_score:.2f}")
        print()
    
    print("=== Repository Statistics ===\n")
    stats = repository.get_classification_statistics()
    
    print(f"Total Evidence: {stats['total_evidence']}")
    print(f"Total Questions: {stats['total_questions']}")
    
    print("\nDimension Distribution:")
    for dimension, count in stats['dimensions'].items():
        print(f"  {dimension}: {count}")
    
    print("\nDecalogue Points Distribution:")
    for point, count in stats['decalogue_points'].items():
        if count > 0:
            print(f"  {point}: {count}")
    
    print("\nDNP Standards Distribution:")
    for standard, count in stats['dnp_standards'].items():
        if count > 0:
            print(f"  {standard}: {count}")
    
    print("\n=== Filtering Examples ===\n")
    
    # Filter by financial dimension
    financial_evidence = repository.filter_by_dimension(EvidenceDimension.FINANCIAL)
    print(f"Financial Evidence ({len(financial_evidence)} items):")
    for evidence in financial_evidence:
        print(f"  - {evidence.title}")
    
    # Filter by sustainability dimension
    sustainability_evidence = repository.filter_by_dimension(EvidenceDimension.SUSTAINABILITY)
    print(f"\nSustainability Evidence ({len(sustainability_evidence)} items):")
    for evidence in sustainability_evidence:
        print(f"  - {evidence.title}")
    
    # Multi-criteria filtering
    strategic_and_innovation = repository.filter_by_multiple_criteria(
        dimensions=[EvidenceDimension.STRATEGIC, EvidenceDimension.INNOVATION],
        operator='AND'
    )
    print(f"\nStrategic AND Innovation Evidence ({len(strategic_and_innovation)} items):")
    for evidence in strategic_and_innovation:
        print(f"  - {evidence.title}")
    
    # Text search
    risk_evidence = repository.search_evidence("risk")
    print(f"\nEvidence mentioning 'risk' ({len(risk_evidence)} items):")
    for evidence in risk_evidence:
        print(f"  - {evidence.title}")
    
    print("\n=== Classification System Demo Complete ===")


if __name__ == "__main__":
    main()