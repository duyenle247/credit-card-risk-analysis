# Phân tích rủi ro tín dụng thẻ

**Dự án cá nhân | SQL Server, Power BI, Python | Tháng 12/2026**

## Mục tiêu và phạm vi

Phân tích mối liên hệ giữa lịch sử thanh toán, hạn mức và nhãn default tháng tiếp theo; xác định các phân khúc cần tìm hiểu thêm. Đây là phân tích mô tả trên dữ liệu công khai, không phải mô hình chấm điểm tín dụng hoặc kết quả triển khai tại ngân hàng.

Nguồn: [UCI Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), Yeh, I. (2009), DOI 10.24432/C55S3H, giấy phép CC BY 4.0. Mẫu gồm 30.000 khách hàng tại Đài Loan, lịch sử tháng 4–9/2005; tiền tệ NT$ (TWD). Nhãn default là nhãn của nguồn, không đồng nghĩa với nợ xấu theo quy định Việt Nam.

## Kết quả chính

| Phân khúc / chỉ số | Khách hàng | Nhãn default | Tỷ lệ default |
|---|---:|---:|---:|
| Toàn mẫu | 30.000 | 6.636 | 22,12% |
| Mã trả chậm kỳ gần nhất từ 2 trở lên | 3.130 | 2.177 | 69,55% |
| Không có mã trả chậm dương trong sáu tháng | 19.931 | 2.334 | 11,71% |
| Có mã trả chậm dương trong 5–6 tháng | 1.639 | 1.114 | 67,97% |
| Hạn mức dưới NT$100.000 | 11.450 | 3.412 | 29,80% |
| Hạn mức từ NT$300.000 | 5.117 | 700 | 13,68% |
| Sao kê tháng 9 lớn hơn hạn mức | 2.115 | 636 | 30,07% |

1. **Tình trạng trả chậm gần nhất phân biệt rõ các nhóm trong mẫu.** Nhóm có mã gần nhất từ 2 trở lên có tỷ lệ default 69,55%, cao hơn 47,43 điểm phần trăm so với toàn mẫu. Đây là mối liên hệ quan sát được, không khẳng định quan hệ nhân quả.
2. **Tần suất trả chậm đi kèm tỷ lệ default cao hơn.** Tỷ lệ tăng từ 11,71% ở nhóm không có mã dương lên 67,97% ở nhóm có mã dương trong 5–6 tháng. Các mã -2 và 0 vẫn được giữ riêng ở phân tích trạng thái, chưa coi là số tháng chậm âm.
3. **Hạn mức thấp đi kèm default cao hơn trong mẫu.** Nhóm dưới NT$100.000 có tỷ lệ 29,80%, so với 13,68% ở nhóm từ NT$300.000. Không suy ra rằng tăng hạn mức sẽ làm giảm default; cần xem thêm hồ sơ và quy trình cấp hạn mức.
4. **Phân khúc kiểm tra bổ sung theo quy tắc minh bạch:** mã gần nhất >=2 và có ít nhất 3 tháng với mã trả chậm dương. Có 1.952 khách hàng (6,51% mẫu), gồm 1.433 default (21,59% tổng số default), tỷ lệ trong nhóm 73,41%. Quy tắc được chọn và đánh giá trên cùng mẫu; không phải độ chính xác hoặc hiệu quả dự báo ngoài mẫu.
5. **Mức sao kê/hạn mức cần được xem cùng lịch sử thanh toán.** Nhóm trên 100% có tỷ lệ default 30,07%; không dùng tỷ lệ này một mình để quyết định tín dụng.
6. **Quy tắc rộng bao phủ tốt hơn.** Chỉ dùng mã gần nhất >=2 cho 3.130 khách hàng, tỷ lệ default 69,55% và 32,81% tổng số default. Điều kiện "ít nhất 3 tháng" loại ra 1.178 khách hàng vẫn có tỷ lệ default 63,16%. Nên dùng quy tắc rộng khi ưu tiên bao phủ, quy tắc hẹp khi nguồn lực xem xét hạn chế.
7. **Tháng 9 không so sánh trực tiếp được với các tháng trước về mã trả chậm.** Mức tăng 14,8% lên 22,7% trùng với thay đổi cách mã hóa: mã 1 có 3.688 khách hàng trong tháng 9, nhiều nhất 28 khách hàng ở mỗi tháng trước. Không diễn giải đây là xu hướng.
8. **Xét tình trạng trả chậm trước, hạn mức sau.** Ở nhóm không chậm, tỷ lệ default giảm từ 18,30% (hạn mức dưới NT$100.000) xuống 9,77% (từ NT$300.000). Ở nhóm chậm từ 2 tháng, tỷ lệ là 68,72%–70,08% ở mọi mức hạn mức.

## Đề xuất kiểm chứng tiếp

- Dùng phân khúc theo lịch sử trả chậm để đề xuất danh sách cần phân tích bổ sung; chưa đưa ra quyết định từ chối, thu hồi hoặc thay đổi hạn mức tự động.
- Nếu có dữ liệu ngân hàng phù hợp, kiểm định quy tắc trên một giai đoạn sau, đánh giá quy mô danh sách, công suất xử lý, độ ổn định và chi phí của các quyết định sai.
- Tìm hiểu riêng nhóm trên hạn mức và kiểm tra định nghĩa số tiền sao kê/chu kỳ thanh toán trước khi diễn giải về dòng tiền hoặc tỷ lệ thu hồi.

## Chất lượng dữ liệu và xử lý

- Giữ toàn bộ 30.000 ID duy nhất; không có ô trống. Giữ 35 dòng trùng đặc điểm nhưng khác ID vì không đủ bằng chứng đó là một khách hàng bị lặp.
- Giữ nguyên mã nguồn. EDUCATION 0/5/6 (345 dòng) được gắn nhãn chưa phân loại; MARRIAGE 0 (54 dòng) vẫn giữ mã gốc.
- Giữ 590 số tiền sao kê tháng 9 âm và 2.115 số tiền sao kê cao hơn hạn mức; không tự xem là lỗi và không cắt ngưỡng.
- Bảng khách hàng có 30.000 dòng; bảng tháng có 180.000 dòng. Kiểm tra khóa khách hàng–tháng không trùng; số tiền từng tháng khớp từng cột tương ứng của dữ liệu nguồn.
- Đối chiếu tổng số của toàn bộ 25 cột từ CSV với bảng SQL; đối chiếu số khách hàng và default của mọi chiều phân khúc về 30.000 và 6.636.

## Giới hạn

Dữ liệu cũ, khác thị trường và không đại diện cho ngân hàng Việt Nam hiện tại. Không có nhãn default mới cho mỗi tháng lịch sử, dữ liệu thu nhập, dư nợ thực tế tại thời điểm default, giá trị thu hồi hoặc kết quả can thiệp. Không ước tính tổn thất kỳ vọng, doanh thu tiết kiệm, NPL theo luật Việt Nam hoặc tác động chính sách. Mọi phân khúc và tỷ lệ là mô tả trong mẫu.

## Cách kiểm tra bằng chứng

SQL nằm trong `sql`; dữ liệu xuất từ các view SQL trong `data/processed`; dashboard trong `powerbi`; số kiểm tra máy đọc được trong `Validation_and_Results.json`. Các nhận định trên có thể đối chiếu với `Segments.csv` và các câu truy vấn đã lưu.
