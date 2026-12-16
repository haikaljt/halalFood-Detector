import { useLocation, useNavigate } from "react-router-dom";
import { useEffect } from "react";

import ProductStatus from "../features/analysis/components/ProductStatus";
import ConfidenceScore from "../features/analysis/components/ConfidenceScore";
import ExtractedText from "../features/analysis/components/ExtractedText";

import formatResult from "../features/analysis/utils/formatResult";

function highlightMatchedTerms(text, matchedTerms = []) {
  if (!text || !matchedTerms.length) return text;

  const escapedTerms = matchedTerms.map((term) =>
    term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"),
  );

  const regex = new RegExp(`(${escapedTerms.join("|")})`, "gi");

  return text.split(regex).map((part, index) => {
    const isMatched = matchedTerms.some(
      (term) => part.toLowerCase() === term.toLowerCase(),
    );

    return isMatched ? (
      <span key={index} className="matched-term-highlight">
        {part}
      </span>
    ) : (
      part
    );
  });
}

function ResultPage() {
  const location = useLocation();
  const navigate = useNavigate();

  const receivedResult = location.state?.result;

  useEffect(() => {
    if (!receivedResult) {
      navigate("/scanner", { replace: true });
    }
  }, [receivedResult, navigate]);

  if (!receivedResult) {
    return null;
  }

  const result = formatResult(receivedResult);

  return (
    <section className="result-page">
      <div className="result-header">
        <span className="section-label">FOOD INGREDIENT ANALYSIS</span>

        <h1>Analysis Result</h1>

        <p>Review the composition detected from your product packaging.</p>
      </div>

      <div className="result-content">
        <div className="result-product-card">
          <span className="result-card-label">Product</span>
          <h2>{result.productName}</h2>
        </div>

        <ProductStatus
          status={result.status}
          reason={result.reason}
          message={result.message}
          matchedTerms={result.matchedTerms}
          reviewDetails={result.reviewDetails}
          reviewNote={result.reviewNote}
          recommendations={result.recommendations}
        />

        {result.confidence != null && (
          <ConfidenceScore score={result.confidence} />
        )}

        <div className="result-section">
          <div className="result-section-header">
            <h2>Analyzed Ingredients</h2>
          </div>

          <div className="extracted-text-content">
            {result.analyzedText ? (
              <p>
                {["non-halal", "haram"].includes(
                  String(result.status).toLowerCase(),
                )
                  ? highlightMatchedTerms(
                      result.analyzedText,
                      result.matchedTerms || [],
                    )
                  : result.analyzedText}
              </p>
            ) : (
              <p className="empty-text">
                No ingredient composition could be extracted.
              </p>
            )}
          </div>
        </div>

        <ExtractedText text={result.extractedText} />

        <div className="result-disclaimer">
          <strong>Important Notice</strong>
          <p>
            This system provides an automated analysis based on visible
            ingredient information. Its output does not represent official halal
            certification or laboratory verification. Ingredients requiring
            further verification should be checked against reliable sources.
          </p>
        </div>

        <button
          type="button"
          className="btn btn-primary"
          onClick={() => navigate("/scanner")}
        >
          Analyze Another Product
        </button>
      </div>
    </section>
  );
}

export default ResultPage;
