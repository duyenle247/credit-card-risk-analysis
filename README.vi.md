# Phân tích rủi ro thẻ tín dụng

**SQL Server · Power BI · Python** | Dự án phân tích dữ liệu cá nhân | [English](README.md)

Bộ phận rủi ro nên xem xét nhóm khách hàng thẻ tín dụng nào trước? Dự án phân tích **30.000 khách hàng** với sáu tháng lịch sử thanh toán để tìm các nhóm có tỷ lệ default tháng tiếp theo cao nhất, đồng thời so sánh 12 quy tắc chọn khách hàng cần xem xét.

**[Dashboard PDF](reports/Credit_Card_Risk_Dashboard.pdf)** · [File Power BI](powerbi/Credit_Card_Risk.pbix) · [SQL](sql) · [DAX measures](powerbi/Measures.dax) · [Báo cáo kết quả](reports/Executive_Summary_VI.md)

![Dashboard trang 1: khách chậm từ 2 tháng default gấp 3 lần trung bình](reports/screenshots/overview.png)

## Ba kết quả chính

1. **Khách hàng chậm từ 2 tháng có tỷ lệ default gấp ba lần trung bình.** Tỷ lệ của nhóm này là 69,55%, so với 22,12% toàn mẫu. Nhóm chỉ chiếm 10,4% khách hàng nhưng chiếm 32,8% tổng số default.
2. **Tình trạng trả chậm quan trọng hơn hạn mức.** Khi đã chậm từ 2 tháng, khoảng 70% khách hàng default ở mọi hạn mức. Hạn mức chỉ giúp phân biệt rủi ro khi khách chậm ít hơn: ở nhóm không chậm, tỷ lệ giảm từ 18,3% (hạn mức thấp) xuống 9,8% (hạn mức cao).
3. **Không nên đọc mức tăng trả chậm trong tháng 9 là xu hướng.** Tỷ lệ khách trả chậm có vẻ tăng từ 14,8% lên 22,7%, nhưng cách mã hóa có vẻ đã khác đi từ tháng đó. Mã 1 (chậm một tháng) có 3.688 khách trong tháng 9, trong khi mỗi tháng trước có nhiều nhất 28 khách.

**Đề xuất:** ưu tiên xem xét 3.130 khách hàng chậm từ 2 tháng. Nếu thêm điều kiện "chậm ít nhất 3 tháng", danh sách còn 1.952 khách, nhưng 1.178 khách bị loại ra vẫn default tới 63,2%. Chỉ nên dùng quy tắc hẹp khi đội ngũ xem xét được khoảng 2.000 khách.

> Đây là các mối liên hệ trong một mẫu lịch sử (Đài Loan, 2005). Chúng không chứng minh quan hệ nhân quả, và các quy tắc chưa được kiểm định trên dữ liệu mới.

## Dashboard

Báo cáo Power BI có bốn trang và 26 DAX measures. Tiêu đề mỗi trang nêu kết luận chính.

| Trang | Câu hỏi được trả lời |
|---|---|
| 1. Tổng quan | Bao nhiêu khách hàng default, nhóm nào nổi bật? |
| 2. Phân khúc rủi ro | Khi khách đã trả chậm, hạn mức còn quan trọng không? |
| 3. Lịch sử thanh toán | Sao kê, thanh toán và trả chậm thay đổi thế nào theo tháng? |
| 4. So sánh quy tắc | Nên xem xét khách hàng nào, và mỗi quy tắc bỏ sót ai? |

![Dashboard trang 2: khi chậm từ 2 tháng, default khoảng 70% ở mọi hạn mức](reports/screenshots/risk-segments.png)

<details>
<summary>Xem trang 3 và 4</summary>

![Dashboard trang 3: mức tăng tháng 9 trùng với thay đổi cách mã hóa](reports/screenshots/payment-history.png)

![Dashboard trang 4: quy tắc 3 tháng loại ra nhóm vẫn default 63%](reports/screenshots/review-rules.png)

</details>

## Kết quả chi tiết

**Tỷ lệ default theo tình trạng trả chậm và hạn mức** ([dữ liệu](data/processed/StatusByLimit.csv))

| Tình trạng gần nhất | Dưới NT$100k | NT$100k đến dưới 300k | Từ NT$300k |
|---|---:|---:|---:|
| Không chậm | 18,30% | 12,20% | 9,77% |
| Chậm 1 tháng | 40,48% | 29,12% | 27,91% |
| **Chậm từ 2 tháng** | **70,08%** | **68,72%** | **69,27%** |

Nhóm chậm từ 2 tháng có hạn mức cao nhất chỉ gồm 179 khách hàng, nên tỷ lệ kém chính xác hơn.

**So sánh các quy tắc** ([đủ 12 quy tắc](data/processed/ReviewRuleComparison.csv))

| Quy tắc | Khách hàng | Tỷ lệ default | Tỷ trọng trong tổng số default |
|---|---:|---:|---:|
| Chậm từ 1 tháng | 6.818 | 50,29% | 51,67% |
| **Chậm từ 2 tháng** | **3.130** | **69,55%** | **32,81%** |
| Chậm từ 2 tháng, và trả chậm ít nhất 3 trong 6 tháng | 1.952 | 73,41% | 21,59% |
| Chậm từ 3 tháng | 463 | 71,92% | 5,02% |

## Cách thực hiện

```text
CSV từ UCI → bảng SQL Server → 5 view SQL → CSV đã kiểm tra → Power BI
```

- **SQL Server:** làm sạch và chuyển dữ liệu thành 180.000 dòng khách hàng–tháng, dùng CTE, `CASE`, `CROSS APPLY` và các window function `LAG`, `FIRST_VALUE`, `ROW_NUMBER`.
- **Python:** nạp dữ liệu, chạy SQL, xuất kết quả và đối chiếu với file nguồn.
- **Power BI:** mô hình một–nhiều từ khách hàng sang lịch sử tháng, kèm một bảng riêng cho các quy tắc.

**Kiểm tra dữ liệu:** tổng của cả 25 cột nguồn khớp giữa CSV và SQL Server, mỗi cặp khách hàng–tháng là duy nhất, và mọi phân khúc đều cộng về 30.000 khách hàng và 6.636 default. Không xóa dòng dữ liệu nào. Các giá trị bất thường, ví dụ 590 sao kê tháng 9 âm, được giữ lại và ghi chú. Xem [phương pháp](docs/METHODOLOGY.md) (tiếng Anh) và [kết quả kiểm tra](reports/publication_validation.json).

## Xem và chạy lại

**Xem báo cáo:** mở [PDF](reports/Credit_Card_Risk_Dashboard.pdf), hoặc tải [PBIX](powerbi/Credit_Card_Risk.pbix) và mở bằng Power BI Desktop. File đã có sẵn dữ liệu nên không cần SQL Server.

**Kiểm tra số liệu** (chỉ cần Python, chạy trong PowerShell):

```powershell
git clone https://github.com/duyenle247/credit-card-risk-analysis.git
cd credit-card-risk-analysis
python -m pip install -r requirements.txt
python scripts/validate_outputs.py
```

**Chạy lại toàn bộ:** cần Windows, SQL Server, sqlcmd và Power BI Desktop. Làm theo [hướng dẫn chạy lại](docs/REPRODUCE.md) (tiếng Anh).

## Cấu trúc thư mục

```text
data/      CSV nguồn và dữ liệu xuất từ SQL
sql/       Bảng, view, truy vấn phân tích và kiểm tra chất lượng
powerbi/   Báo cáo PBIX, dự án PBIP chỉnh sửa được và DAX measures
reports/   Dashboard PDF, ảnh chụp và báo cáo kết quả
scripts/   Quy trình SQL, script tạo Power BI và kiểm tra kết quả
docs/      Phương pháp, từ điển dữ liệu và hướng dẫn chạy lại
```

## Giới hạn

- Dữ liệu tại Đài Loan năm 2005, không đại diện cho ngân hàng Việt Nam hiện nay. Số tiền tính bằng NT$ (TWD). Nhãn default không đồng nghĩa với nợ xấu theo quy định Việt Nam.
- Các quy tắc được chọn và đánh giá trên cùng một mẫu. Bước tiếp theo là kiểm định trên một nhóm khách hàng ở giai đoạn sau.
- Mỗi khách hàng chỉ có một nhãn default, nên không tính được tỷ lệ default cho từng tháng lịch sử.
- Nguồn không giải thích đầy đủ mã thanh toán `-2` và `0`. Hai mã này được giữ thành nhóm riêng; "không chậm" nghĩa là không ghi nhận trả chậm. Xem [từ điển dữ liệu](docs/data-dictionary.vi.md).

## Nguồn dữ liệu

Yeh, I. (2009). [Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients) [Dataset]. UCI Machine Learning Repository. [DOI: 10.24432/C55S3H](https://doi.org/10.24432/C55S3H). Giấy phép CC BY 4.0; xem [DATA_LICENSE.md](DATA_LICENSE.md).
