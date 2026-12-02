
function ProductStatus({ status, reason, matchedTerms = [] }) {
  const statusConfig = {
    halal: {
      label: "Halal",
      description: "The model classified this product composition as halal.",
      className: "status-halal",
    },
    "non-halal": {
      label: "Haram",
      description: "The model classified this product composition as haram.",
      className: "status-non-halal",
    },
    syubhat: {
      label: "Needs Review",
      description:
        "Some ingredients require further verification before a conclusion can be made.",
      className: "status-syubhat",
    },
  };

  const currentStatus = statusConfig[status] || statusConfig.syubhat;

  return (
    <div className={`product-status ${currentStatus.className}`}>
      <div className="product-status-indicator"></div>

      <div>
        <span className="product-status-label">Analysis Result</span>
        <h2>{currentStatus.label}</h2>
        <p>{reason || currentStatus.description}</p>

        {matchedTerms.length > 0 && (
          <p className="matched-terms">
            <strong>Matched terms:</strong>{" "}
            {matchedTerms.join(", ")}
          </p>
        )}
      </div>
    </div>
  );
}

export default ProductStatus;
