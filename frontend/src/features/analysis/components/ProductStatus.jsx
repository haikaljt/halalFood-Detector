function ProductStatus({
  status,
  reason,
  message,
  matchedTerms = [],
  reviewDetails = [],
  reviewNote,
  recommendations = [],
}) {
  const statusConfig = {
    halal: {
      label: "Halal",
      description:
        "No listed prohibited or review ingredient indicator was detected.",
      className: "status-halal",
    },
    "non-halal": {
      label: "Haram",
      description:
        "An ingredient identified by the application's rules requires attention.",
      className: "status-non-halal",
    },
    syubhat: {
      label: "Syubhat/Perlu Verifikasi",
      description: "Status kehalalan produk belum dapat dipastikan.",
      className: "status-syubhat",
    },
  };

  const currentStatus = statusConfig[status] || statusConfig.syubhat;
  const isNeedsReview = status === "syubhat";

  return (
    <div className={`product-status ${currentStatus.className}`}>
      <div className="product-status-indicator"></div>

      <div className="product-status-content">
        <span className="product-status-label">Analysis Result</span>

        <h2>{currentStatus.label}</h2>

        <p>
          {isNeedsReview
            ? message || currentStatus.description
            : reason || currentStatus.description}
        </p>

        {isNeedsReview && (
          <>
            {reviewDetails.length > 0 && (
              <div className="review-details">
                <h3>Ingredients Requiring Verification</h3>

                {reviewDetails.map((item, index) => (
                  <div
                    className="review-ingredient-item"
                    key={`${item.ingredient}-${index}`}
                  >
                    <strong>{item.ingredient}</strong>
                    <p>{item.reason}</p>
                  </div>
                ))}
              </div>
            )}

            {reviewDetails.length === 0 && reviewNote && (
              <div className="review-note">
                <p>{reviewNote}</p>
              </div>
            )}

            {recommendations.length > 0 && (
              <div className="review-recommendations">
                <h3>Recommended Actions</h3>

                <ul>
                  {recommendations.map((recommendation, index) => (
                    <li key={index}>{recommendation}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}

        {!isNeedsReview && matchedTerms.length > 0 && (
          <p className="matched-terms">
            <strong>Matched terms:</strong>{" "}
            {matchedTerms.map((term, index) => (
              <span key={`${term}-${index}`}>
                <span className="matched-term-highlight">{term}</span>
                {index < matchedTerms.length - 1 && ", "}
              </span>
            ))}
          </p>
        )}
      </div>
    </div>
  );
}

export default ProductStatus;
