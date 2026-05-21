import sys
import os
import cv2
import pickle
import face_alignment
import numpy as np
import torch
from tqdm import tqdm

def process_video(video_path):
    # Initialize Face Detector (CUDA if available, else CPU)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    
    # FIX: Changed LandmarksType._2D to LandmarksType.TWO_D for newer library versions
    try:
        fa = face_alignment.FaceAlignment(face_alignment.LandmarksType.TWO_D, flip_input=False, device=device)
    except AttributeError:
        # Fallback for older versions just in case
        fa = face_alignment.FaceAlignment(face_alignment.LandmarksType._2D, flip_input=False, device=device)

    lip_path = os.path.splitext(video_path)[0] + ".lip.mp4"
    bbox_path = os.path.splitext(video_path)[0] + ".bbox.pkl"
    
    print(f"Processing: {video_path}")
    print(f"Output Lip Video: {lip_path}")
    print(f"Output BBox: {bbox_path}")

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    # 96x96 is the standard input size for AV-HuBERT/Fairseq models
    out = cv2.VideoWriter(lip_path, cv2.VideoWriter_fourcc(*'mp4v'), fps, (96, 96))
    
    bbox_list = []
    
    for _ in tqdm(range(total_frames)):
        ret, frame = cap.read()
        if not ret:
            break
            
        # Detect landmarks
        try:
            preds = fa.get_landmarks(frame)
        except Exception as e:
            preds = None

        if preds:
            # Get mouth landmarks (Indices 48-68 are the mouth)
            shape = preds[0]
            mouth_points = shape[48:68]
            
            # Calculate Center
            mx = int(np.mean(mouth_points[:, 0]))
            my = int(np.mean(mouth_points[:, 1]))
            
            # Crop 96x96 around the mouth center
            half_size = 48
            y1, y2 = my - half_size, my + half_size
            x1, x2 = mx - half_size, mx + half_size
            
            # Handle edges (padding if necessary)
            h, w, _ = frame.shape
            
            # Safe extraction logic
            if y1 < 0 or y2 > h or x1 < 0 or x2 > w:
                # If face is too close to edge, just resize the whole frame (fallback)
                crop = cv2.resize(frame, (96, 96))
                # Save dummy bbox
                bbox_list.append((0, 0, w, h))
            else:
                crop = frame[y1:y2, x1:x2]
                crop = cv2.resize(crop, (96, 96))
                # Save the coordinates (needed to put the face back later)
                bbox_list.append((y1, y2, x1, x2))
                
            out.write(crop)
        else:
            # If no face detected, write a black frame to keep sync
            out.write(np.zeros((96, 96, 3), dtype=np.uint8))
            bbox_list.append(None)

    cap.release()
    out.release()
    
    # Save the bounding box data
    with open(bbox_path, 'wb') as f:
        pickle.dump(bbox_list, f)
        
    print("Preprocessing complete!")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python preprocess.py <video_path>")
    else:
        process_video(sys.argv[1])