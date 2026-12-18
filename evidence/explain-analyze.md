# EXPLAIN ANALYZE — оптимізація запиту курсів

## Запит
```sql
SELECT id, title FROM courses_course
WHERE status = 'published'
ORDER BY created_at DESC
LIMIT 20;