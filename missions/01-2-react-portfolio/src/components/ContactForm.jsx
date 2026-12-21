import { useState } from 'react';
import styles from './ContactForm.module.css';

const INITIAL_VALUES = { name: '', email: '', message: '' };
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function validate(values) {
  const errors = {};
  if (!values.name.trim()) errors.name = '이름을 입력해 주세요.';
  if (!values.email.trim()) {
    errors.email = '이메일을 입력해 주세요.';
  } else if (!EMAIL_PATTERN.test(values.email.trim())) {
    errors.email = '이메일 형식이 올바르지 않아요. (예: name@example.com)';
  }
  if (!values.message.trim()) {
    errors.message = '메시지를 입력해 주세요.';
  } else if (values.message.trim().length < 10) {
    errors.message = '메시지는 10자 이상 적어 주세요.';
  }
  return errors;
}

// controlled component: 입력값을 state로 관리하고, 변경 시 spread로 불변성을 지킨다.
export default function ContactForm() {
  const [values, setValues] = useState(INITIAL_VALUES);
  const [errors, setErrors] = useState({});
  const [submitted, setSubmitted] = useState(false);

  const handleChange = (event) => {
    const { name, value } = event.target;
    setValues((prev) => ({ ...prev, [name]: value }));
    // 고치는 중인 필드의 에러는 지워 준다.
    setErrors((prev) => ({ ...prev, [name]: undefined }));
    setSubmitted(false);
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    const nextErrors = validate(values);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      setSubmitted(false);
      return;
    }
    // 데모 폼이라 실제로 전송하지 않는다. 성공 상태만 보여 준다.
    setSubmitted(true);
    setValues(INITIAL_VALUES);
  };

  const fieldClass = (field) =>
    errors[field] ? `${styles.input} ${styles.inputError}` : styles.input;

  return (
    <form className={styles.form} onSubmit={handleSubmit} noValidate>
      <div className={styles.field}>
        <label htmlFor="contact-name">이름 *</label>
        <input
          id="contact-name"
          name="name"
          type="text"
          className={fieldClass('name')}
          value={values.name}
          onChange={handleChange}
          placeholder="이름을 입력하세요"
          aria-invalid={Boolean(errors.name)}
          aria-describedby={errors.name ? 'contact-name-error' : undefined}
        />
        {errors.name && (
          <p id="contact-name-error" className={styles.error} role="alert">
            {errors.name}
          </p>
        )}
      </div>

      <div className={styles.field}>
        <label htmlFor="contact-email">이메일 *</label>
        <input
          id="contact-email"
          name="email"
          type="email"
          className={fieldClass('email')}
          value={values.email}
          onChange={handleChange}
          placeholder="name@example.com"
          aria-invalid={Boolean(errors.email)}
          aria-describedby={errors.email ? 'contact-email-error' : undefined}
        />
        {errors.email && (
          <p id="contact-email-error" className={styles.error} role="alert">
            {errors.email}
          </p>
        )}
      </div>

      <div className={styles.field}>
        <label htmlFor="contact-message">메시지 *</label>
        <textarea
          id="contact-message"
          name="message"
          rows={5}
          className={fieldClass('message')}
          value={values.message}
          onChange={handleChange}
          placeholder="하고 싶은 말을 적어 주세요 (10자 이상)"
          aria-invalid={Boolean(errors.message)}
          aria-describedby={errors.message ? 'contact-message-error' : undefined}
        />
        {errors.message && (
          <p id="contact-message-error" className={styles.error} role="alert">
            {errors.message}
          </p>
        )}
      </div>

      {submitted && (
        <p className={styles.success} role="status">
          ✅ 입력이 확인됐어요! 이 폼은 데모라 실제로 전송되지는 않습니다.
        </p>
      )}

      <button type="submit" className="btn">
        보내기
      </button>
      <p className={styles.note}>
        공개 연락 이메일은 두지 않았어요. GitHub 프로필로 찾아와 주세요.
      </p>
    </form>
  );
}
