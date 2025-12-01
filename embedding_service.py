# embedding_service.py
from facenet_pytorch import InceptionResnetV1, MTCNN
from PIL import Image
import torch
import numpy as np
from io import BytesIO

device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

# Load models once at import time
mtcnn = MTCNN(image_size=160, margin=0, device=device, keep_all=False)
resnet = InceptionResnetV1(pretrained='vggface2').eval().to(device)

def pil_from_bytes(image_bytes: bytes):
    return Image.open(BytesIO(image_bytes)).convert('RGB')

def preprocess_pil(image: Image.Image):
    """
    Attempt to detect a face with MTCNN and return the cropped face.
    If detection fails, resize the whole image to 160x160 (fallback).
    Returns a PIL Image sized 160x160.
    """
    # Try MTCNN detection (returns PIL image or None)
    face = mtcnn(image)
    if face is not None:
        # face is a torch tensor [C,H,W] in [-1,1] range (transformed)
        # Convert back to PIL-compatible tensor: resnet expects normalized tensor
        # We'll return the tensor directly below.
        return face.unsqueeze(0)  # shape (1,3,160,160)
    else:
        # fallback: resize whole image, convert to tensor
        from torchvision import transforms
        transform = transforms.Compose([
            transforms.Resize((160, 160)),
            transforms.ToTensor(),
            transforms.Normalize([0.5], [0.5])
        ])
        tensor = transform(image).unsqueeze(0).to(device)
        return tensor

def compute_embedding_from_bytes(image_bytes: bytes) -> np.ndarray:
    """
    Returns a single 512-d float32 numpy embedding for the provided image bytes.
    """
    img = pil_from_bytes(image_bytes)
    tensor = preprocess_pil(img)  # shape (1,3,160,160) on device
    with torch.no_grad():
        embedding = resnet(tensor.to(device))
    emb_np = embedding.cpu().numpy().astype('float32')[0]
    return emb_np
