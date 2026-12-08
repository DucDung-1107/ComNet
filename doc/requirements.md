<h1 align="center">PROJECT REPORT OUTLINE</h1>

<p align="center"><span style="color:#d00000"><strong>[CẦN THAY: TÊN ĐỀ TÀI / HỆ THỐNG]</strong></span></p>

> Đây là khung mục lục và dàn ý viết báo cáo. Mọi nội dung màu đỏ là câu hỏi hoặc placeholder bắt buộc phải thay bằng thông tin đúng của dự án; không giữ nguyên chúng trong bản nộp.

## Mục lục dự kiến

1. Abstract
2. Introduction
3. Background and Preliminaries
4. Problem Setup and Requirements
5. Proposed System and Design
6. Demo Plan and Experimental Architecture
7. Results and Evaluation
8. Discussion
9. Conclusion and Future Work
10. References
11. Appendices

---

## 1. Abstract

Tóm tắt trong 150--250 từ: vấn đề, giải pháp, cách demo/đánh giá, kết quả chính và ý nghĩa của kết quả.

- <span style="color:#d00000"><strong>Vấn đề cụ thể mà dự án giải quyết là gì, và đối tượng nào bị ảnh hưởng?</strong></span>
- <span style="color:#d00000"><strong>Hệ thống/giải pháp đề xuất gồm những thành phần chính nào?</strong></span>
- <span style="color:#d00000"><strong>Demo hay thí nghiệm đã kiểm tra những kịch bản nào?</strong></span>
- <span style="color:#d00000"><strong>Kết quả định lượng hoặc quan sát quan trọng nhất là gì?</strong></span>

## 2. Introduction

### 2.1. Motivation and context

Giới thiệu bối cảnh thực tế, lý do chủ đề quan trọng và phạm vi ứng dụng.

- <span style="color:#d00000"><strong>Vì sao bài toán này đáng giải quyết trong bối cảnh mạng máy tính hiện nay?</strong></span>
- <span style="color:#d00000"><strong>Giải pháp hiện có gặp hạn chế nào?</strong></span>

### 2.2. Problem statement

Phát biểu rõ đầu vào, đầu ra mong muốn và ràng buộc của bài toán.

- <span style="color:#d00000"><strong>Hệ thống nhận dữ liệu/gói tin/yêu cầu gì, xử lý ra sao và trả về kết quả gì?</strong></span>
- <span style="color:#d00000"><strong>Giả định, giới hạn và tiêu chí thành công của dự án là gì?</strong></span>

### 2.3. Contributions and report roadmap

Liệt kê 2--4 đóng góp có thể kiểm chứng; kết thúc bằng cấu trúc của báo cáo.

- <span style="color:#d00000"><strong>Đóng góp nào là thiết kế, đóng góp nào đã được hiện thực và đóng góp nào đã được đo lường?</strong></span>

## 3. Background and Preliminaries

Trình bày đủ lý thuyết để độc giả hiểu các quyết định thiết kế, không biến phần này thành giáo trình chung chung.

### 3.1. Networking concepts and protocols

- <span style="color:#d00000"><strong>Các khái niệm/giao thức nào thực sự được dùng: mô hình TCP/IP, socket, TCP/UDP, DNS, HTTP, routing, congestion control, VLAN, hay bảo mật mạng?</strong></span>
- <span style="color:#d00000"><strong>Mỗi khái niệm ảnh hưởng trực tiếp tới thành phần nào trong hệ thống?</strong></span>

### 3.2. Metrics and baseline concepts

- <span style="color:#d00000"><strong>Sẽ dùng metric nào: latency, throughput, packet loss, jitter, delivery rate, CPU/memory, availability hay accuracy?</strong></span>
- <span style="color:#d00000"><strong>Metric được đo ở đâu, đơn vị gì và giá trị tốt/xấu được diễn giải thế nào?</strong></span>

### 3.3. Related approaches

- <span style="color:#d00000"><strong>Có giải pháp hoặc công cụ nào tương tự? Dự án khác chúng ở điểm nào?</strong></span>

## 4. Problem Setup and Requirements

### 4.1. Scope, actors, and use cases

- <span style="color:#d00000"><strong>Ai hoặc dịch vụ nào tương tác với hệ thống? Luồng sử dụng chính và luồng lỗi là gì?</strong></span>
- <span style="color:#d00000"><strong>Những khả năng nào nằm ngoài phạm vi của phiên bản này?</strong></span>

### 4.2. Functional requirements

Liệt kê yêu cầu có mã FR-01, FR-02, ...; mỗi yêu cầu phải kiểm thử/demonstrate được.

- <span style="color:#d00000"><strong>Hệ thống bắt buộc phải làm được những hành động nào?</strong></span>
- <span style="color:#d00000"><strong>Với dữ liệu đầu vào không hợp lệ hoặc lỗi kết nối, hệ thống phản hồi thế nào?</strong></span>

### 4.3. Non-functional requirements

- <span style="color:#d00000"><strong>Yêu cầu về hiệu năng, độ tin cậy, khả năng mở rộng, an toàn và khả dụng là gì?</strong></span>
- <span style="color:#d00000"><strong>Ngưỡng định lượng nào dùng để chấp nhận hay không chấp nhận hệ thống?</strong></span>

## 5. Proposed System and Design

### 5.1. System overview

Đặt một sơ đồ kiến trúc tổng thể và mô tả luồng dữ liệu end-to-end.

- <span style="color:#d00000"><strong>Các node/service/client/database nào tồn tại? Chúng giao tiếp qua giao thức và cổng nào?</strong></span>
- <span style="color:#d00000"><strong>Dữ liệu đi từ nguồn đến đích qua những bước nào?</strong></span>

### 5.2. Component design

- <span style="color:#d00000"><strong>Trách nhiệm, giao diện vào/ra và trạng thái của từng module là gì?</strong></span>
- <span style="color:#d00000"><strong>Điểm nào là quyết định thiết kế quan trọng, và vì sao chọn nó thay vì phương án khác?</strong></span>

### 5.3. Reliability and security design

- <span style="color:#d00000"><strong>Hệ thống xử lý timeout, retry, mất gói, trùng lặp, lỗi node hoặc lỗi mạng như thế nào?</strong></span>
- <span style="color:#d00000"><strong>Có xác thực, phân quyền, mã hóa hoặc kiểm soát đầu vào nào không?</strong></span>

## 6. Demo Plan and Experimental Architecture

### 6.1. Demo objectives and scenarios

Phần demo phải chứng minh yêu cầu, không chỉ trình diễn giao diện.

- <span style="color:#d00000"><strong>Demo sẽ chứng minh 3--5 khả năng quan trọng nào?</strong></span>
- <span style="color:#d00000"><strong>Mỗi kịch bản có trigger, bước thực hiện, kết quả kỳ vọng và bằng chứng nào?</strong></span>
- <span style="color:#d00000"><strong>Có demo được tình huống lỗi, tải cao hoặc gián đoạn mạng không?</strong></span>

### 6.2. Experimental environment

- <span style="color:#d00000"><strong>Thí nghiệm chạy trên máy thật, VM, Docker, Mininet, GNS3, ns-3 hay cloud? Phiên bản phần mềm là gì?</strong></span>
- <span style="color:#d00000"><strong>Số lượng node, topology, băng thông, độ trễ, workload và thời gian chạy được cấu hình thế nào?</strong></span>
- <span style="color:#d00000"><strong>Làm thế nào để một người khác tái lập cấu hình này?</strong></span>

### 6.3. Measurement protocol

- <span style="color:#d00000"><strong>Dữ liệu được thu bằng công cụ nào và được lặp bao nhiêu lần?</strong></span>
- <span style="color:#d00000"><strong>Baseline nào dùng để so sánh, và cách giữ công bằng giữa các phương án là gì?</strong></span>

## 7. Results and Evaluation

### 7.1. Functional validation

- <span style="color:#d00000"><strong>Yêu cầu FR nào đã pass/fail? Dẫn chứng bằng log, screenshot, test case hay video demo nào?</strong></span>

### 7.2. Quantitative results

- <span style="color:#d00000"><strong>Biểu đồ/bảng nào trả lời trực tiếp từng metric và từng câu hỏi đánh giá?</strong></span>
- <span style="color:#d00000"><strong>Kết quả thay đổi thế nào khi tăng số node, lưu lượng, lỗi mạng hoặc kích thước dữ liệu?</strong></span>
- <span style="color:#d00000"><strong>Kết quả có độ biến thiên, trung bình, p95 hoặc khoảng tin cậy không?</strong></span>

### 7.3. Comparison against baselines

- <span style="color:#d00000"><strong>Giải pháp đề xuất hơn/kém baseline bao nhiêu và trade-off là gì?</strong></span>

## 8. Discussion

- <span style="color:#d00000"><strong>Điều gì giải thích các kết quả quan sát được?</strong></span>
- <span style="color:#d00000"><strong>Trường hợp nào hệ thống hoạt động kém, không hỗ trợ hoặc chưa được kiểm chứng?</strong></span>
- <span style="color:#d00000"><strong>Rủi ro đối với khả năng áp dụng thực tế và tính khái quát của kết quả là gì?</strong></span>

## 9. Conclusion and Future Work

Tóm tắt vấn đề, giải pháp, bằng chứng chính và giới hạn; không thêm tuyên bố mới chưa có trong phần kết quả.

- <span style="color:#d00000"><strong>Dự án đã trả lời câu hỏi ban đầu đến đâu?</strong></span>
- <span style="color:#d00000"><strong>Bằng chứng mạnh nhất cho kết luận là gì?</strong></span>
- <span style="color:#d00000"><strong>Ba hướng phát triển tiếp theo có thể triển khai và đánh giá được là gì?</strong></span>

## 10. References

- <span style="color:#d00000"><strong>Liệt kê tài liệu lý thuyết, RFC, paper, documentation và công cụ đã được trích dẫn trong báo cáo theo một định dạng thống nhất.</strong></span>

## 11. Appendices

- <span style="color:#d00000"><strong>Để topology chi tiết, cấu hình, API/message format, test cases, log rút gọn, hướng dẫn chạy và liên kết video demo ở đây.</strong></span>
