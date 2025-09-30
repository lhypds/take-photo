#!/usr/bin/env python3
"""
HTTPS version of the photo server for camera stream functionality
"""
from flask import Flask, request, render_template_string, send_from_directory
import os
import time
import ssl

app = Flask(__name__)
UPLOAD_FOLDER = '.upload'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Simple index with a photo upload form
@app.route("/", methods=["GET"])
def index():
    return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Photo Upload</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
                .upload-form { max-width: 500px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
                .photo-button { background: #28a745; color: white; padding: 15px 30px; border: none; border-radius: 5px; cursor: pointer; width: 100%; margin: 10px 0; font-size: 16px; }
                .photo-button:hover { background: #218838; }
                .photo-button:nth-child(4) { background: #17a2b8; }
                .photo-button:nth-child(4):hover { background: #138496; }
                .upload-button { background: #007cba; color: white; padding: 15px 30px; border: none; border-radius: 5px; cursor: pointer; width: 100%; margin: 10px 0; font-size: 16px; }
                .upload-button:hover { background: #005a87; }
                .upload-button:disabled { background: #ccc; cursor: not-allowed; }
                .photo-list { margin: 15px 0; padding: 10px; background: #f8f9fa; border-radius: 5px; }
                .photo-item { display: flex; justify-content: space-between; align-items: center; padding: 5px 0; border-bottom: 1px solid #dee2e6; }
                .photo-item:last-child { border-bottom: none; }
                .remove-btn { background: #dc3545; color: white; border: none; padding: 5px 10px; border-radius: 3px; cursor: pointer; font-size: 12px; }
                .remove-btn:hover { background: #c82333; }
                .hidden { display: none; }
                .preview-img { width: 50px; height: 50px; object-fit: cover; border-radius: 3px; margin-right: 10px; }
                .timer-display { font-size: 24px; font-weight: bold; color: #007cba; text-align: center; margin: 10px 0; }
                .burst-controls { display: flex; gap: 10px; margin: 10px 0; }
                .burst-input { flex: 1; padding: 10px; border: 1px solid #ddd; border-radius: 5px; }
                .quick-button { background: #ffc107; color: #212529; padding: 10px 15px; border: none; border-radius: 5px; cursor: pointer; font-size: 14px; }
                .quick-button:hover { background: #e0a800; }
            </style>
        </head>
        <body>
            <div class="upload-form">
                <h1>Take and Upload Photos (HTTPS)</h1>
                
                <!-- Hidden file inputs -->
                <input type="file" accept="image/*" multiple id="galleryInput" class="hidden">
                
                <!-- Camera Stream -->
                <div id="cameraContainer" class="hidden" style="text-align: center; margin: 15px 0;">
                    <video id="videoStream" autoplay playsinline style="width: 100%; max-width: 400px; border-radius: 10px; border: 2px solid #007cba;"></video>
                    <canvas id="photoCanvas" class="hidden"></canvas>
                    <div style="margin-top: 10px;">
                        <button type="button" class="photo-button" onclick="capturePhoto()" style="background: #dc3545;">📸 Capture Photo</button>
                        <button type="button" class="photo-button" onclick="stopCamera()" style="background: #6c757d;">⏹ Stop Camera</button>
                    </div>
                </div>
                
                <!-- Photo Buttons -->
                <button type="button" class="photo-button" onclick="startCameraStream()" id="streamBtn" style="background: #28a745;">📹 Start Camera</button>
                <button type="button" class="photo-button" onclick="selectFromGallery()" style="background: #17a2b8;">📱 Select from Gallery</button>
                
                <!-- Photo List -->
                <div id="photoList" class="photo-list hidden">
                    <h3>Photos to Upload:</h3>
                    <div id="photoItems"></div>
                </div>
                
                <!-- Upload Form -->
                <form id="uploadForm" method="post" action="/upload" enctype="multipart/form-data">
                    <button type="submit" class="upload-button" id="uploadBtn" disabled>Upload All Photos</button>
                </form>
                
                <p><em>� Use "Start Camera" for continuous photo capture! Take multiple photos rapidly, then upload them all together. Camera stream works on this HTTPS version!</em></p>
            </div>
            
            <script>
                let photoFiles = [];
                let photoCounter = 1;
                let videoStream = null;
                let cameraActive = false;
                
                async function startCameraStream() {
                    try {
                        // Check if MediaDevices API is available
                        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                            throw new Error('Camera API not supported. Please use HTTPS or update your browser.');
                        }
                        
                        // Request camera access
                        videoStream = await navigator.mediaDevices.getUserMedia({ 
                            video: { 
                                facingMode: 'environment',
                                width: { ideal: 1280 },
                                height: { ideal: 720 }
                            }
                        });
                        
                        const video = document.getElementById('videoStream');
                        const container = document.getElementById('cameraContainer');
                        const streamBtn = document.getElementById('streamBtn');
                        
                        // Set up video stream
                        video.srcObject = videoStream;
                        container.classList.remove('hidden');
                        streamBtn.textContent = '📹 Camera Active';
                        streamBtn.style.background = '#dc3545';
                        streamBtn.disabled = true;
                        
                        cameraActive = true;
                        
                        // Wait for video to load
                        video.addEventListener('loadedmetadata', () => {
                            console.log('Camera loaded:', video.videoWidth + 'x' + video.videoHeight);
                        });
                        
                    } catch (error) {
                        let errorMessage = 'Camera access failed: ';
                        
                        if (error.name === 'NotAllowedError') {
                            errorMessage += 'Permission denied. Please allow camera access.';
                        } else if (error.name === 'NotFoundError') {
                            errorMessage += 'No camera found on this device.';
                        } else if (error.name === 'NotSupportedError') {
                            errorMessage += 'Camera not supported by this browser.';
                        } else if (error.message.includes('HTTPS')) {
                            errorMessage += 'Camera requires HTTPS connection or localhost.';
                        } else {
                            errorMessage += error.message || 'Unknown error occurred.';
                        }
                        
                        alert(errorMessage + '\\n\\nPlease try accessing via localhost or using HTTPS.');
                        console.error('Camera error:', error);
                    }
                }
                
                function capturePhoto() {
                    if (!cameraActive || !videoStream) {
                        alert('Camera is not active!');
                        return;
                    }
                    
                    const video = document.getElementById('videoStream');
                    const canvas = document.getElementById('photoCanvas');
                    const ctx = canvas.getContext('2d');
                    
                    // Set canvas size to match video
                    canvas.width = video.videoWidth;
                    canvas.height = video.videoHeight;
                    
                    // Draw current video frame to canvas
                    ctx.drawImage(video, 0, 0);
                    
                    // Convert canvas to blob
                    canvas.toBlob(function(blob) {
                        // Create a file from the blob
                        const timestamp = Date.now();
                        const file = new File([blob], `photo_${timestamp}.jpg`, { type: 'image/jpeg' });
                        
                        // Add to photo list
                        photoFiles.push(file);
                        addPhotoToList(file);
                        updateUploadButton();
                        
                        // Show success feedback
                        const captureBtn = document.querySelector('[onclick="capturePhoto()"]');
                        const originalText = captureBtn.textContent;
                        captureBtn.textContent = `✅ Photo ${photoFiles.length} Captured!`;
                        captureBtn.style.background = '#28a745';
                        
                        setTimeout(() => {
                            captureBtn.textContent = originalText;
                            captureBtn.style.background = '#dc3545';
                        }, 1000);
                        
                    }, 'image/jpeg', 0.8);
                }
                
                function stopCamera() {
                    if (videoStream) {
                        // Stop all video tracks
                        videoStream.getTracks().forEach(track => track.stop());
                        videoStream = null;
                    }
                    
                    const container = document.getElementById('cameraContainer');
                    const streamBtn = document.getElementById('streamBtn');
                    
                    container.classList.add('hidden');
                    streamBtn.textContent = '📹 Start Camera';
                    streamBtn.style.background = '#28a745';
                    streamBtn.disabled = false;
                    
                    cameraActive = false;
                }
                
                function selectFromGallery() {
                    document.getElementById('galleryInput').click();
                }
                
                document.getElementById('galleryInput').addEventListener('change', function(e) {
                    const files = Array.from(e.target.files);
                    files.forEach(file => {
                        if (file) {
                            photoFiles.push(file);
                            addPhotoToList(file);
                        }
                    });
                    updateUploadButton();
                    // Reset the input so we can select more photos
                    e.target.value = '';
                });
                
                function addPhotoToList(file) {
                    const photoList = document.getElementById('photoList');
                    const photoItems = document.getElementById('photoItems');
                    
                    // Show the photo list
                    photoList.classList.remove('hidden');
                    
                    // Create preview
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        const photoItem = document.createElement('div');
                        photoItem.className = 'photo-item';
                        photoItem.innerHTML = `
                            <div style="display: flex; align-items: center;">
                                <img src="${e.target.result}" class="preview-img" alt="Photo ${photoCounter}">
                                <span>Photo ${photoCounter} (${(file.size/1024).toFixed(1)}KB)</span>
                            </div>
                            <button type="button" class="remove-btn" onclick="removePhoto(${photoFiles.length - 1}, this.parentElement)">Remove</button>
                        `;
                        photoItems.appendChild(photoItem);
                    };
                    reader.readAsDataURL(file);
                    photoCounter++;
                }
                
                function removePhoto(index, element) {
                    photoFiles.splice(index, 1);
                    element.remove();
                    updateUploadButton();
                    
                    // Hide photo list if no photos
                    if (photoFiles.length === 0) {
                        document.getElementById('photoList').classList.add('hidden');
                        photoCounter = 1;
                    }
                    
                    // Re-index remaining photos
                    rebuildPhotoList();
                }
                
                function rebuildPhotoList() {
                    const photoItems = document.getElementById('photoItems');
                    photoItems.innerHTML = '';
                    photoCounter = 1;
                    photoFiles.forEach(file => addPhotoToList(file));
                }
                
                function updateUploadButton() {
                    const uploadBtn = document.getElementById('uploadBtn');
                    if (photoFiles.length > 0) {
                        uploadBtn.disabled = false;
                        uploadBtn.textContent = `Upload ${photoFiles.length} Photo${photoFiles.length > 1 ? 's' : ''}`;
                    } else {
                        uploadBtn.disabled = true;
                        uploadBtn.textContent = 'Upload All Photos';
                    }
                }
                
                document.getElementById('uploadForm').addEventListener('submit', function(e) {
                    e.preventDefault();
                    
                    if (photoFiles.length === 0) {
                        alert('Please take at least one photo first!');
                        return;
                    }
                    
                    // Create FormData and add all photos
                    const formData = new FormData();
                    photoFiles.forEach(file => {
                        formData.append('photos', file);
                    });
                    
                    // Upload using fetch
                    fetch('/upload', {
                        method: 'POST',
                        body: formData
                    })
                    .then(response => response.text())
                    .then(result => {
                        alert('Upload complete!\\n\\n' + result);
                        // Clear the photo list
                        photoFiles = [];
                        document.getElementById('photoList').classList.add('hidden');
                        document.getElementById('photoItems').innerHTML = '';
                        updateUploadButton();
                        photoCounter = 1;
                    })
                    .catch(error => {
                        alert('Upload failed: ' + error);
                    });
                });
            </script>
        </body>
        </html>
    """)

@app.route("/upload", methods=["POST"])
def upload():
    files = request.files.getlist("photos")
    print(f"Received {len(files)} files")  # Debug info
    
    uploaded_count = 0
    uploaded_files = []
    errors = []
    
    for file in files:
        if file and file.filename:
            try:
                # Add timestamp to avoid filename conflicts
                filename = f"{file.filename}"
                filepath = os.path.join(UPLOAD_FOLDER, filename)
                file.save(filepath)
                uploaded_files.append(filename)
                uploaded_count += 1
                print(f"Saved file: {filename}")  # Debug info
            except Exception as e:
                errors.append(f"Error uploading {file.filename}: {str(e)}")
                print(f"Error saving {file.filename}: {str(e)}")  # Debug info
        else:
            if file:
                errors.append(f"File has no name: {file}")
            print(f"Skipped file with no filename")  # Debug info
    
    # Return detailed response
    response_parts = []
    if uploaded_count > 0:
        response_parts.append(f"Successfully uploaded {uploaded_count} photo(s): {', '.join(uploaded_files)}")
    if errors:
        response_parts.append(f"Errors: {'; '.join(errors)}")
    if uploaded_count == 0 and not errors:
        response_parts.append("No valid photos were found to upload.")
    
    return "<br>".join(response_parts)

@app.route("/photos", methods=["GET"])
def list_photos():
    photos = []
    if os.path.exists(UPLOAD_FOLDER):
        photos = [f for f in os.listdir(UPLOAD_FOLDER) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]
    
    if photos:
        photo_links = [f'<li><a href="/photo/{photo}" target="_blank">{photo}</a></li>' for photo in photos]
        return f"<h2>Uploaded Photos ({len(photos)} total):</h2><ul>{''.join(photo_links)}</ul><br><a href='/'>← Back to Upload</a>"
    else:
        return "<h2>No photos uploaded yet</h2><br><a href='/'>← Back to Upload</a>"

@app.route("/photo/<filename>")
def serve_photo(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

if __name__ == "__main__":
    # Create a simple self-signed certificate context
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    
    try:
        # Try to use existing certificate files
        context.load_cert_chain('cert.pem', 'key.pem')
        print("Using existing certificate files")
    except FileNotFoundError:
        # Create self-signed certificate if none exists
        print("Creating self-signed certificate...")
        os.system('openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/CN=localhost"')
        context.load_cert_chain('cert.pem', 'key.pem')
        print("Certificate created successfully")
    
    print("Starting HTTPS server...")
    print("Access at: https://localhost:5001")
    print("Note: You may need to accept the self-signed certificate warning in your browser")
    
    app.run(host="0.0.0.0", port=5001, ssl_context=context, debug=True)
