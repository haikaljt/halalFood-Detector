
import { useEffect, useRef, useState } from "react";

import useImageUpload from "../hooks/useImageUpload";
import UploadZone from "./UploadZone";
import CameraCapture from "./CameraCapture";
import ImagePreview from "../../../components/shared/ImagePreview";

function ImageUploader({ onImageChange }) {
  const {
    file,
    previewUrl,
    error,
    handleFileSelect,
    removeImage,
  } = useImageUpload();

  const inputRef = useRef(null);
  const [isCameraOpen, setIsCameraOpen] = useState(false);

  useEffect(() => {
    if (onImageChange) {
      onImageChange(file);
    }
  }, [file, onImageChange]);

  function openFilePicker() {
    inputRef.current?.click();
  }

  function handleChange(event) {
    const selectedFile = event.target.files[0];

    if (selectedFile) {
      handleFileSelect(selectedFile);
    }

    event.target.value = "";
  }

  function handleRemove() {
    removeImage();
  }

  function handleCameraCapture(photoFile) {
    handleFileSelect(photoFile);
    setIsCameraOpen(false);
  }

  return (
    <div className="image-uploader">
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={handleChange}
        hidden
      />

      {file && previewUrl ? (
        <ImagePreview
          file={file}
          previewUrl={previewUrl}
          onRemove={handleRemove}
          onChange={openFilePicker}
          onTakePhoto={() => setIsCameraOpen(true)}
        />
      ) : (
        <UploadZone
          onFileSelect={handleFileSelect}
          onOpenCamera={() => setIsCameraOpen(true)}
          error={error}
        />
      )}

      {error && file && (
        <p className="upload-error" role="alert">
          {error}
        </p>
      )}

      {isCameraOpen && (
        <CameraCapture
          onCapture={handleCameraCapture}
          onClose={() => setIsCameraOpen(false)}
        />
      )}
    </div>
  );
}

export default ImageUploader;
