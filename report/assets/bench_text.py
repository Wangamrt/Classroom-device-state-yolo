"""Mục 5.6 của báo cáo: benchmark 11 mô hình x 3 seed. Được build_report.py gọi qua write(globals())."""
import pandas as pd


def write(g):
    P, H3, B, TABLE, FIGURE, fmt = g["P"], g["H3"], g["B"], g["TABLE"], g["FIGURE"], g["fmt"]
    BENCH = g["BENCH"]
    FIGB = BENCH / "figures"

    raw = pd.read_csv(BENCH / "accuracy_raw.csv")
    summ = pd.read_csv(BENCH / "benchmark_summary.csv").set_index("Mô hình")
    mean = raw.drop(columns="seed").groupby("Mô hình").mean()
    std = raw.drop(columns="seed").groupby("Mô hình").std()
    order = summ.index.tolist()          # đã sắp theo mAP@0.5:0.95 giảm dần
    n_models, n_seeds = len(order), raw["seed"].nunique()

    def ms(m, c):
        return f"{fmt(mean.loc[m, c])} ± {fmt(std.loc[m, c])}"

    def fig_next(): return g["fig_no"][0] + 1
    def tab_next(): return g["tab_no"][0] + 1

    # ------------------------------------------------------------------ thiết lập
    H3("5.6.1. Thiết lập")
    P(f"Để biết YOLO26 đứng ở đâu so với các thế hệ trước, nhóm huấn luyện thêm {n_models} mô hình trên cùng tập dữ liệu "
      "chia theo phòng: bảy bản nano (YOLOv5n, YOLOv8n, YOLOv9t, YOLOv10n, YOLO11n, YOLO12n, YOLO26n), ba bản small "
      "(YOLOv8s, YOLO11s, YOLO26s) và RT-DETR-l. Mọi mô hình dùng ảnh 960, tối đa 100 epoch, early stopping sau 30 "
      "epoch không cải thiện và cùng tham số tăng cường dữ liệu như E2. Batch là 16 với bản nano, 8 với bản small và 4 "
      f"với RT-DETR-l để vừa 8 GB bộ nhớ GPU. Mỗi mô hình được train {n_seeds} lần với seed 0, 1, 2, tổng cộng "
      f"{n_models * n_seeds} lần train. Độ chính xác trong các bảng dưới đây là trung bình ± độ lệch chuẩn trên {n_seeds} seed.")
    P("Tốc độ đo trên trọng số của seed 0, batch 1, ảnh 960. Trên GPU, mỗi mô hình chạy 3 ảnh khởi động rồi lấy trung "
      "bình trên 20 ảnh test đã nạp sẵn trong bộ nhớ; thời gian tính gồm tiền xử lý, chạy mạng và hậu xử lý, không tính "
      "đọc ảnh từ ổ đĩa. Trên CPU (PyTorch và ONNX Runtime), nhóm chỉ đo trên 8 ảnh vì chạy chậm. Ở lần chạy đầu, hai lần "
      "train RT-DETR-l (seed 0 và 2) dừng giữa chừng ở epoch 18 và 10 mà không ghi lại lỗi; nhóm chạy lại hai lần này và "
      "cả hai đều hoàn tất.")

    # ------------------------------------------------------------------ độ chính xác
    H3("5.6.2. Độ chính xác")
    rows = []
    for m in order:
        rows.append([m, fmt(mean.loc[m, "Precision"]), fmt(mean.loc[m, "Recall"]), ms(m, "mAP@0.5"), ms(m, "mAP@0.5:0.95"),
                     fmt(mean.loc[m, "Tham số (M)"], 2), fmt(mean.loc[m, "GFLOPs@960"], 1), fmt(mean.loc[m, "Train (phút)"], 1)])
    t_acc = tab_next()
    TABLE(["Mô hình", "P", "R", "mAP@0.5", "mAP@0.5:0.95", "Tham số (M)", "GFLOPs", "Train (phút)"], rows,
          f"Độ chính xác của {n_models} mô hình trên tập test (trung bình ± độ lệch chuẩn, {n_seeds} seed)",
          widths=[2.6, 1.3, 1.3, 2.6, 2.6, 1.6, 1.6, 1.6], font=9)

    P(f"Bảng {t_acc} xếp các mô hình theo mAP@0.5:0.95. RT-DETR-l đứng đầu với mAP@0.5 = {ms('RT-DETR-l', 'mAP@0.5')} và "
      f"mAP@0.5:0.95 = {ms('RT-DETR-l', 'mAP@0.5:0.95')}, cao hơn mô hình YOLO tốt nhất (YOLO11s, "
      f"{ms('YOLO11s', 'mAP@0.5:0.95')}) khoảng 0,07 mAP@0.5:0.95. Đổi lại, RT-DETR-l có 32,8 triệu tham số và 242 GFLOPs, "
      "gấp khoảng 3,5 lần số tham số và 5 lần GFLOPs của YOLO11s. Nó cũng có recall cao nhất (0,864), tức là bỏ sót ít "
      "thiết bị hơn các mô hình YOLO.")
    P("Giữa các bản nano, thế hệ mới hơn không cho kết quả tốt hơn một cách rõ ràng. mAP@0.5:0.95 của bảy bản nano chỉ "
      "nằm trong khoảng 0,566 (YOLOv8n) đến 0,598 (YOLO11n), chênh 0,032, trong khi độ lệch chuẩn giữa các seed của từng "
      "mô hình lên tới 0,037. YOLO26n đạt 0,571 ± 0,015, xếp gần cuối nhóm nano, còn YOLOv5n đạt 0,579. Với 20 ảnh test, "
      "nhóm không thể kết luận thế hệ nào tốt hơn trong nhóm nano.")
    P("Tăng kích cỡ từ nano lên small có tác dụng rõ hơn nhiều. YOLO11s hơn YOLO11n 0,064 và YOLO26s hơn YOLO26n 0,077 "
      f"mAP@0.5:0.95, lớn hơn hẳn độ lệch giữa các seed. Ngoại lệ là YOLOv8s ({ms('YOLOv8s', 'mAP@0.5:0.95')}), không hơn "
      "YOLO11n dù có số tham số gấp 4 lần.")
    P(f"YOLO26s trong benchmark có cùng cấu hình với E3 (batch 8), nên cho đúng kết quả 3 seed của E3 ở mục 5.2: "
      f"{ms('YOLO26s', 'mAP@0.5')} mAP@0.5. Các bản nano trong benchmark dùng batch 16 thay vì 8 như E2 và E4, nên số liệu "
      f"hơi khác mục 5.2. Ở benchmark, YOLO11n ({ms('YOLO11n', 'mAP@0.5:0.95')} mAP@0.5:0.95) cao hơn YOLO26n "
      f"({ms('YOLO26n', 'mAP@0.5:0.95')}), ngược với thứ tự ở mục 5.2; điều này củng cố kết luận rằng hai mô hình chưa "
      "phân biệt được trên dữ liệu này.")

    pc = pd.read_csv(BENCH / "per_class_map50.csv").set_index("Mô hình")
    f_heat = fig_next()
    FIGURE(FIGB / "per_class_heatmap.png", "mAP@0.5 theo lớp của các mô hình benchmark (trung bình 3 seed)", 16)
    yolo = pc.drop(index="RT-DETR-l")
    P(f"Hình {f_heat} cho thấy mọi mô hình đều gặp khó ở hai lớp aircon_on và fan_on, giống phân tích lỗi ở mục 5.4. "
      f"Mô hình YOLO tốt nhất ở hai lớp này chỉ đạt {fmt(yolo['aircon_on'].max())} (aircon_on, YOLO11s) và "
      f"{fmt(yolo['fan_on'].max())} (fan_on, YOLO26s). RT-DETR-l đạt {fmt(pc.loc['RT-DETR-l', 'aircon_on'])} và "
      f"{fmt(pc.loc['RT-DETR-l', 'fan_on'])}, và phần lớn khoảng cách giữa RT-DETR-l với các mô hình YOLO nằm ở hai lớp này "
      "cùng aircon_off. Ngược lại, board_off và board_on gần như được nhận đúng hết ở mọi mô hình (0,90 trở lên).")
    P("YOLO12n mất trung bình 62 phút cho một lần train, trong khi các bản nano khác chỉ mất 4 đến 7 phút với cùng số "
      "epoch. Kiến trúc của YOLO12n dựa nhiều vào khối attention; trên máy này chi phí train của nó cao hơn khoảng 10 lần "
      "mà độ chính xác không hơn các bản nano khác.")

    # ------------------------------------------------------------------ tốc độ
    H3("5.6.3. Tốc độ")
    rows = []
    for m in order:
        r = summ.loc[m]
        rows.append([m, fmt(r["GPU FP32 total (ms)"], 1), fmt(r["GPU FP32 FPS"], 0), fmt(r["GPU FP16 total (ms)"], 1),
                     fmt(r["Post (ms)"], 2), fmt(r["CPU infer (ms)"], 0), fmt(r["ONNX-CPU infer (ms)"], 0),
                     "có" if isinstance(r["Pareto"], str) and r["Pareto"].strip() else " "])
    t_spd = tab_next()
    TABLE(["Mô hình", "GPU FP32 (ms)", "FPS", "GPU FP16 (ms)", "Hậu xử lý (ms)", "CPU (ms)", "ONNX CPU (ms)", "Pareto"], rows,
          "Tốc độ xử lý một ảnh 960 (batch 1, trọng số seed 0)",
          widths=[2.6, 1.8, 1.3, 1.8, 1.8, 1.6, 1.8, 1.4], font=9)
    P(f"Cột GPU trong Bảng {t_spd} là tổng thời gian tiền xử lý, chạy mạng và hậu xử lý; cột CPU và ONNX CPU chỉ tính "
      "phần chạy mạng. Pareto đánh dấu các mô hình không bị mô hình nào khác vượt cả về mAP@0.5:0.95 lẫn độ trễ GPU.",
      italic=True, size=11)
    f_pareto = fig_next()
    FIGURE(FIGB / "accuracy_vs_latency.png",
           "mAP@0.5:0.95 và độ trễ GPU của các mô hình; kích thước điểm tỉ lệ với số tham số", 14.5)
    P(f"Ba mô hình nằm trên đường Pareto (Hình {f_pareto}). YOLOv5n nhanh nhất (13,1 ms, khoảng 76 ảnh/giây) với "
      "mAP@0.5:0.95 = 0,579. YOLO11s chậm hơn 2 ms nhưng mAP@0.5:0.95 cao hơn 0,08. RT-DETR-l chính xác nhất nhưng mất "
      "48,1 ms, chậm hơn YOLO11s khoảng 3 lần. YOLO26s không nằm trên đường Pareto vì YOLO11s vừa nhanh hơn 0,8 ms vừa "
      "cao hơn 0,014 mAP@0.5:0.95, nhưng chênh lệch này nhỏ hơn độ lệch chuẩn giữa các seed của YOLO26s (0,035).")
    P("Trên GPU với batch 1, số GFLOPs không quyết định độ trễ. YOLO11n (15 GFLOPs) mất 20,0 ms, chậm hơn YOLO11s "
      "(49 GFLOPs, 15,1 ms); YOLOv9t và YOLO12n là hai bản nano chậm nhất (27,4 và 24,5 ms) dù GFLOPs không cao. Với ảnh "
      "đơn lẻ, GPU không chạy hết công suất, nên thời gian phụ thuộc nhiều vào số lớp và số phép tính nhỏ phải gọi lần "
      "lượt hơn là tổng khối lượng tính toán. Trên CPU thì ngược lại: các bản nano mất 40 đến 69 ms, các bản small khoảng "
      "100 đến 109 ms và RT-DETR-l mất 773 ms.")
    P("Hậu xử lý chỉ chiếm 0,9 đến 2,3 ms trong tổng thời gian ở mọi mô hình. YOLO26n, vốn bỏ bước NMS, mất 1,47 ms, so "
      "với 1,63 ms của YOLOv8n và 2,27 ms của YOLO11n. Trên GPU này, lợi ích của việc bỏ NMS vì vậy không quá 1 ms mỗi "
      "ảnh; phần lớn thời gian nằm ở bước chạy mạng.")
    P("FP16 không giúp đều các mô hình. RT-DETR-l giảm từ 48,1 xuống 38,7 ms, YOLO11n từ 20,0 xuống 15,2 ms và YOLOv8s "
      "từ 15,3 xuống 12,3 ms, nhưng YOLO11s, YOLO26s và YOLOv5n còn chậm hơn một chút so với FP32. ONNX Runtime với cấu "
      "hình mặc định chậm hơn PyTorch trên CPU ở 10 trên 11 mô hình, ví dụ YOLO26n từ 42,6 lên 55,4 ms; riêng RT-DETR-l "
      "nhanh hơn (773 xuống 667 ms). Nhóm chưa thử tối ưu "
      "ONNX Runtime (số luồng, lượng tử hóa), và số đo CPU chỉ lấy trên 8 ảnh nên chỉ có giá trị tham khảo.")
    f_q = fig_next()
    FIGURE(FIGB / "qualitative_A5_P2_03_jpe.png",
           "Dự đoán của 11 mô hình (seed 0) trên ảnh test A5_P2_03, ảnh có 26 đối tượng", 16)
    P(f"Hình {f_q} so sánh dự đoán của các mô hình trên ảnh test A5_P2_03, một trong hai ảnh test có nhiều đối tượng "
      "nhất. Các mô hình đều tìm được những thiết bị lớn ở gần; khác biệt nằm ở dãy đèn nhỏ phía xa và ở trạng thái của "
      "điều hòa, nơi nhiều mô hình đoán aircon_on trong khi mô hình khác đoán aircon_off cho cùng một thiết bị.")

    # ------------------------------------------------------------------ nhận xét
    H3("5.6.4. Lựa chọn mô hình")
    P("Với bài toán giám sát phòng học, ứng dụng chỉ cần khoảng 1 ảnh mỗi giây, nên cả ba mô hình trên đường Pareto đều "
      "đủ nhanh khi có GPU. Nếu chạy trên GPU, RT-DETR-l là lựa chọn chính xác nhất (khoảng 21 ảnh/giây). Nếu chạy trên "
      "CPU hoặc thiết bị nhỏ, YOLO11s hoặc YOLO26s cân bằng tốt hơn, khoảng 100 ms mỗi ảnh trên CPU. Ứng dụng demo hiện "
      "vẫn dùng E3 (YOLO26s, seed 0) vì đã được kiểm tra đầy đủ ở các mục trước. Muốn dùng RT-DETR-l thì cần sửa app/gradio_app.py để nạp "
      "mô hình bằng lớp RTDETR của Ultralytics thay cho lớp YOLO.")
