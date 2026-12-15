# Từ điển dữ liệu và quyết định xử lý

Đọc cùng tài liệu UCI: https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients

Mỗi dòng của CSV là một khách hàng. Số tiền giữ nguyên đơn vị **NT$ (TWD)**, không phải VND.

| Cột / nhóm cột | Cách đọc |
|---|---|
| ID | Mã khách hàng; giữ làm khóa, không dùng làm biến giải thích |
| LIMIT_BAL | Hạn mức tín dụng |
| SEX | Mã giới tính; 1 nam, 2 nữ theo tài liệu nguồn |
| EDUCATION | 1 sau đại học, 2 đại học, 3 trung học, 4 khác; 0/5/6 xuất hiện thực tế nhưng chưa được mô tả trong bảng mã chính |
| MARRIAGE | 1 kết hôn, 2 độc thân, 3 khác; 0 chưa có mô tả trong bảng mã chính |
| AGE | Tuổi |
| PAY_0, PAY_2…PAY_6 | Mã trạng thái thanh toán, không phải số tiền; giữ nguyên mã gốc |
| BILL_AMT1…BILL_AMT6 | Số tiền sao kê |
| PAY_AMT1…PAY_AMT6 | Số tiền thanh toán |
| DEFAULT_NEXT_MONTH | Nhãn default của tháng tiếp theo: 1 có, 0 không; tên gốc là `default payment next month` |

## Ánh xạ tháng

| Tháng lịch sử | Mã trạng thái | Sao kê | Thanh toán |
|---|---|---|---|
| 2005-09 | PAY_0 | BILL_AMT1 | PAY_AMT1 |
| 2005-08 | PAY_2 | BILL_AMT2 | PAY_AMT2 |
| 2005-07 | PAY_3 | BILL_AMT3 | PAY_AMT3 |
| 2005-06 | PAY_4 | BILL_AMT4 | PAY_AMT4 |
| 2005-05 | PAY_5 | BILL_AMT5 | PAY_AMT5 |
| 2005-04 | PAY_6 | BILL_AMT6 | PAY_AMT6 |

Chú ý tên `PAY_0` ứng với tháng gần nhất; nguồn không có cột `PAY_1`.

## Quy tắc cần tự ghi vào báo cáo làm sạch

- Theo mô tả UCI, mã -1 là thanh toán đúng hạn; mã dương chỉ mức trễ tính theo tháng. Mã -2 và 0 tồn tại trong file nhưng phần mô tả công khai đã kiểm tra chưa giải thích đầy đủ. Giữ các mã này riêng, chưa tự gán ý nghĩa chính xác; nếu dùng `PAY_x > 0` để xác định trả chậm thì công bố quy tắc đó.
- Có thể gộp EDUCATION 0/5/6 thành nhóm `Chưa phân loại`, MARRIAGE 0 thành `Chưa phân loại`. Đây là quyết định phân tích; giữ thêm cột mã gốc để truy vết.
- Giá trị sao kê âm, tỷ lệ sao kê/hạn mức >100%, hoặc thanh toán lớn hơn sao kê cần được kiểm tra. Chúng không tự động là lỗi; chưa xóa, cắt ngưỡng hoặc thay bằng 0.
- Với mẫu số bằng 0, để tỷ lệ là NULL/blank; không tự đổi thành 0%.
- Tỷ lệ PAY_AMT/BILL_AMT cùng tháng chỉ là chỉ số mô tả. Không gọi là tỷ lệ thu hồi nợ hoặc phần trăm hóa đơn đã trả nếu chưa xác minh quan hệ kỳ sao kê và kỳ thanh toán.
- Có sáu tháng lịch sử nhưng chỉ một nhãn default tương lai mỗi khách hàng. Không dựng biểu đồ “default rate từng tháng lịch sử” như thể có sáu nhãn khác nhau; không tính roll rate đầy đủ từ các mã chưa được xác minh.
- Không đồng nhất default với nợ xấu theo quy định Việt Nam. Kết quả là mối liên hệ trên dữ liệu lịch sử; không chứng minh nguyên nhân và không tự động áp dụng cho ngân hàng Việt Nam hiện tại.
