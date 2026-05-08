from ultralytics import YOLO
import torch

def main():
    print("GPU available:", torch.cuda.is_available())
    print("GPU:", torch.cuda.get_device_name(0))

    model = YOLO("yolov8n.pt")

    model.train(
        data=r"C:\Users\Amir_\Downloads\tennisball.v2i.yolov8\data.yaml",
        epochs=80,
        imgsz=640,
        batch=8,
        device=0,
        workers=0
    )

if __name__ == "__main__":
    main()