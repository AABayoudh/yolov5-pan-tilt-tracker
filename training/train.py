from ultralytics import YOLO

if __name__ == "__main__":
    model = YOLO('yolov5s.pt')

    model.train(
        data="data.yaml",
        epochs=120,
        imgsz=640,
        batch=16,
        device=0,
        workers=4
    )