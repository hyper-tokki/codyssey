-- 주요 조회 쿼리 모음. 각 쿼리 위 주석이 목적이다.

-- Q1. 대출 가능한 책을 제목순으로 5권만 (WHERE + ORDER BY + LIMIT)
SELECT id, title, genre, available_copies
FROM books
WHERE available_copies > 0
ORDER BY title
LIMIT 5;

-- Q2. 책과 저자 이름 함께 조회 (JOIN 1: books-authors)
SELECT b.title, a.name AS author, b.published_year
FROM books b
JOIN authors a ON a.id = b.author_id
ORDER BY b.published_year;

-- Q3. 아직 반납하지 않은 대출 목록: 책·회원·반납기한 (JOIN 2: loans-books-members)
SELECT b.title, m.name AS member, l.loan_date, l.due_date
FROM loans l
JOIN books b   ON b.id = l.book_id
JOIN members m ON m.id = l.member_id
WHERE l.returned_at IS NULL
ORDER BY l.due_date;

-- Q4. 장르별 책 수와 총 보유 권수 (GROUP BY 1)
SELECT genre, COUNT(*) AS title_count, SUM(total_copies) AS copies
FROM books
GROUP BY genre
ORDER BY title_count DESC;

-- Q5. 저자별 보유 도서 수 (GROUP BY 2 + JOIN)
SELECT a.name, COUNT(b.id) AS book_count
FROM authors a
LEFT JOIN books b ON b.author_id = a.id
GROUP BY a.id, a.name
ORDER BY book_count DESC, a.name;

-- Q6. 대출이 2회 이상인 인기 도서 (GROUP BY + HAVING)
SELECT b.title, COUNT(l.id) AS loan_count
FROM books b
JOIN loans l ON l.book_id = b.id
GROUP BY b.id, b.title
HAVING COUNT(l.id) >= 2
ORDER BY loan_count DESC;

-- Q7. 한 번도 대출되지 않은 책 (서브쿼리 NOT IN)
SELECT title, genre
FROM books
WHERE id NOT IN (SELECT book_id FROM loans)
ORDER BY title;

-- Q8. '한국문학' 태그가 붙은 책 (N:M JOIN: books-book_tags-tags)
SELECT b.title
FROM books b
JOIN book_tags bt ON bt.book_id = b.id
JOIN tags t       ON t.id = bt.tag_id
WHERE t.name = '한국문학'
ORDER BY b.title;

-- Q9. 회원별 누적 대출 횟수 상위 3명 (GROUP BY + ORDER BY + LIMIT)
SELECT m.name, COUNT(l.id) AS loan_count
FROM members m
LEFT JOIN loans l ON l.member_id = m.id
GROUP BY m.id, m.name
ORDER BY loan_count DESC, m.name
LIMIT 3;

-- Q10. 평균 출판 연도보다 오래된 고전 목록 (서브쿼리 스칼라 비교)
SELECT title, published_year
FROM books
WHERE published_year < (SELECT AVG(published_year) FROM books)
ORDER BY published_year;
