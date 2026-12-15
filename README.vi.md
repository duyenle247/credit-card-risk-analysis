# Phân tích rủi ro tín dụng thẻ

**Dự án cá nhân | SQL Server · Power BI · Python**

[English README](README.md) · [Dashboard Power BI](powerbi/Credit_Card_Risk.pbix) · [Dashboard PDF](reports/Credit_Card_Risk_Dashboard.pdf) · [Báo cáo tiếng Việt](reports/Executive_Summary_VI.md)

## Mục tiêu

Phân tích 30.000 khách hàng thẻ tín dụng để tìm hiểu mối liên hệ giữa lịch sử trả chậm, hạn mức, số tiền sao kê và nhãn default tháng tiếp theo. Xem cả tỷ lệ lẫn quy mô của từng nhóm để xác định các giả thuyết cần kiểm chứng thêm.

![Trang tổng quan](reports/screenshots/overview.png)

## Kết quả chính

| Nhóm | Khách hàng | Default | Tỷ lệ default |
|---|---:|---:|---:|
| Toàn mẫu | 30.000 | 6.636 | 22,12% |
| Mã trả chậm gần nhất từ 2 trở lên | 3.130 | 2.177 | 69,55% |
| Không có mã dương trong sáu kỳ | 19.931 | 2.334 | 11,71% |
| Có mã dương trong 5–6 kỳ | 1.639 | 1.114 | 67,97% |
| Hạn mức dưới NT$100.000 | 11.450 | 3.412 | 29,80% |
| Hạn mức từ NT$300.000 | 5.117 | 700 | 13,68% |

Phân khúc review kết hợp mã kỳ gần nhất >=2 và ít nhất ba kỳ mang mã trả chậm dương. Nhóm này có 1.952 khách hàng, gồm 1.433 default: tỷ lệ trong nhóm 73,41%, chiếm 6,51% khách hàng và 21,59% tổng số default. Quy tắc được chọn và xem xét trên cùng mẫu; đây chưa phải kết quả dự báo ngoài mẫu.

## Sản phẩm trong repository

- SQL tạo bảng gốc, ba view phân tích, câu truy vấn kết quả và kiểm tra dữ liệu.
- Bảng khách hàng 30.000 dòng và lịch sử 180.000 dòng khách hàng–tháng.
- Dashboard Power BI ba trang, mô hình hai bảng, 16 DAX measures; bản PBIX có dữ liệu để xem ngay.
- PDF, ảnh dashboard, báo cáo kết quả và bằng chứng kiểm tra.
- Script chạy lại quy trình và tạo lại dự án Power BI theo thư mục checkout.

## Cách xem và chạy lại

1. Tải [PBIX](powerbi/Credit_Card_Risk.pbix), mở bằng Power BI Desktop để xem bản đã lưu; không cần SQL Server để xem dữ liệu snapshot.
2. Có thể xem [PDF](reports/Credit_Card_Risk_Dashboard.pdf) trực tiếp để đọc nhanh ba trang.
3. Đọc [hướng dẫn chạy lại](docs/REPRODUCE.md). Lệnh cơ bản sau khi cài pandas là:

```powershell
python scripts/validate_outputs.py
python scripts/run_analysis.py --server "lpc:.\SQLEXPRESS"
python scripts/build_powerbi_project.py
```

4. Mở `powerbi/Credit_Card_Risk.pbip` và Refresh. Script đặt tham số Power Query `DataFolder` theo đường dẫn checkout hiện tại. Nếu chuyển thư mục, chạy lại builder hoặc sửa tham số đó.

Power BI đọc CSV xuất từ SQL, không phải DirectQuery. Khi cập nhật logic SQL, cần chạy lại pipeline để xuất CSV, sau đó Refresh Power BI.

## Hiểu mô hình và chỉ số

`CustomerRisk[CustomerID]` là phía 1; `CustomerMonthly[CustomerID]` là phía nhiều. Bộ lọc đi từ khách hàng sang lịch sử tháng.

- Default rate: số khách hàng có nhãn 1 / số khách hàng trong cùng phạm vi lọc.
- Số tháng trả chậm trong dự án: số kỳ có mã dương; không phải tổng các mã và không khẳng định các kỳ liên tiếp.
- Tỷ lệ khách hàng–tháng có mã trả chậm dương là 13,90%; đây là chỉ số khác với default rate 22,12%.
- Mỗi khách hàng chỉ có một nhãn kết quả tương lai, nên không dựng default rate cho từng tháng lịch sử.

## Dữ liệu và quyết định xử lý

Nguồn [UCI Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), Yeh, I. (2009), DOI 10.24432/C55S3H, giấy phép CC BY 4.0. Dữ liệu tại Đài Loan, lịch sử tháng 4–9/2005; số tiền NT$ (TWD), không phải VND.

Giữ toàn bộ 30.000 ID. Không xóa 35 dòng trùng đặc điểm nhưng khác ID; giữ số tiền sao kê âm và tỷ lệ trên hạn mức để kiểm tra. Mã học vấn chưa rõ được phân loại riêng. Mã thanh toán -2 và 0 được giữ nguyên, chưa tự diễn giải thành số tháng chậm âm. Xem [từ điển dữ liệu](docs/data-dictionary.vi.md) và [phương pháp](docs/METHODOLOGY.md).

## Giới hạn

Đây là phân tích mô tả trên dữ liệu lịch sử, chưa có mô hình machine learning, kiểm định ngoài mẫu hoặc bằng chứng giảm tổn thất. Không suy ra rằng tăng hạn mức sẽ làm giảm default. Nhãn default không tự động tương đương nợ xấu theo quy định Việt Nam. Không có dữ liệu đủ để tuyên bố tiết kiệm chi phí, tính tổn thất thực tế hoặc hiệu quả can thiệp.

## Đọc thêm

- [Báo cáo tiếng Việt](reports/Executive_Summary_VI.md)
- [Tổng kết tiếng Anh](reports/Executive_Summary_EN.md)
- [Công thức DAX](powerbi/Measures.dax)
- [Điều kiện sử dụng dữ liệu](DATA_LICENSE.md)
