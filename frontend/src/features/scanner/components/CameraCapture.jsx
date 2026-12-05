
import { useEffect, useRef, useState } from "react";

function CameraCapture({ onCapture, onClose }) {
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const [devices, setDevices] = useState([]);
  const [activeDeviceId, setActiveDeviceId] = useState("");
  const [isStarting, setIsStarting] = useState(true);
  const [error, setError] = useState("");

  function stopCurrentStream() {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }

  useEffect(() => {
    let cancelled = false;

    async function initializeCamera() {
      try {
        if (!navigator.mediaDevices?.getUserMedia) {
          throw new Error(
            "Camera is not supported by this browser or connection."
          );
        }

        const stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: "environment" },
          },
          audio: false,
        });

        if (cancelled) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }

        streamRef.current = stream;

        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }

        const availableDevices =
          await navigator.mediaDevices.enumerateDevices();

        if (cancelled) return;

        const videoDevices = availableDevices.filter(
          (device) => device.kind === "videoinput"
        );

        setDevices(videoDevices);

        const currentDeviceId =
          stream.getVideoTracks()[0]?.getSettings()?.deviceId || "";

        setActiveDeviceId(currentDeviceId);
        setIsStarting(false);
      } catch (err) {
        if (cancelled) return;

        let message = "Unable to access the camera.";

        if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
          message =
            "Camera permission was denied. Please allow camera access in your browser settings.";
        } else if (
          err.name === "NotFoundError" ||
          err.name === "DevicesNotFoundError"
        ) {
          message = "No camera was found on this device.";
        } else if (err.name === "NotReadableError") {
          message =
            "The camera is currently being used by another application.";
        } else if (err.message) {
          message = err.message;
        }

        setError(message);
        setIsStarting(false);
      }
    }

    initializeCamera();

    return () => {
      cancelled = true;

      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
      }
    };
  }, []);

  async function switchCamera() {
    if (devices.length < 2 || isStarting) return;

    const currentIndex = devices.findIndex(
      (device) => device.deviceId === activeDeviceId
    );

    const nextIndex = (currentIndex + 1) % devices.length;
    const nextDevice = devices[nextIndex];

    setIsStarting(true);
    setError("");

    stopCurrentStream();

    try {
      const newStream = await navigator.mediaDevices.getUserMedia({
        video: {
          deviceId: { exact: nextDevice.deviceId },
        },
        audio: false,
      });

      streamRef.current = newStream;

      if (videoRef.current) {
        videoRef.current.srcObject = newStream;
        await videoRef.current.play();
      }

      setActiveDeviceId(nextDevice.deviceId);
      setIsStarting(false);
    } catch (err) {
      setError("Unable to switch camera. Please try again.");
      setIsStarting(false);
    }
  }

  function capturePhoto() {
    const video = videoRef.current;

    if (!video || !video.videoWidth || !video.videoHeight) {
      setError("Camera is not ready. Please wait a moment.");
      return;
    }

    const canvas = document.createElement("canvas");

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");

    if (!context) {
      setError("Unable to process the captured photo.");
      return;
    }

    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setError("Failed to capture the photo. Please try again.");
          return;
        }

        const photoFile = new File(
          [blob],
          `camera-capture-${Date.now()}.jpg`,
          { type: "image/jpeg" }
        );

        stopCurrentStream();
        onCapture(photoFile);
      },
      "image/jpeg",
      0.9
    );
  }

  function handleClose() {
    stopCurrentStream();
    onClose();
  }

  return (
    <div className="camera-overlay">
      <div className="camera-dialog">
        <div className="camera-header">
          <div>
            <h2>Take Product Photo</h2>
            <p>Position the product inside the camera frame.</p>
          </div>

          <button
            type="button"
            className="camera-close-button"
            onClick={handleClose}
            aria-label="Close camera"
          >
            &times;
          </button>
        </div>

        <div className="camera-view">
          {isStarting && (
            <div className="camera-message">
              <div className="camera-spinner"></div>
              <p>Starting camera...</p>
            </div>
          )}

          {error && (
            <div className="camera-message camera-error">
              <p>{error}</p>
            </div>
          )}

          <video
            ref={videoRef}
            className="camera-video"
            autoPlay
            playsInline
            muted
            style={{ display: error ? "none" : "block" }}
          />
        </div>

        {!error && (
          <div className="camera-controls">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleClose}
            >
              Cancel
            </button>

            {devices.length > 1 && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={switchCamera}
                disabled={isStarting}
              >
                Switch Camera
              </button>
            )}

            <button
              type="button"
              className="btn btn-primary"
              onClick={capturePhoto}
              disabled={isStarting}
            >
              Capture Photo
            </button>
          </div>
        )}

        {error && (
          <div className="camera-controls">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleClose}
            >
              Close
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default CameraCapture;
