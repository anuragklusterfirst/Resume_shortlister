# import streamlit as st

# def job_form():
#     st.subheader("Job Description Input")
#     form_type = st.radio("How would you like to provide the Job Description?", ["Paragraph", "Form Fields", "Upload Word File"])
#     jd_text = ""
#     job_role = ""
#     min_exp = 0
#     min_edu = ""
#     key_skills = []
#     if form_type == "Paragraph":
#         jd_text = st.text_area("Paste Job Description (JD) as a paragraph")
#     elif form_type == "Form Fields":
#         job_role = st.text_input("Job Role/Title")
#         min_exp = st.number_input("Minimum Years of Experience", min_value=0, max_value=50, value=2)
#         min_edu = st.selectbox("Minimum Education", ["Any", "Diploma", "Bachelor's", "Master's", "PhD"])
#         key_skills = st.text_input("Key Skills (comma separated)")
#         jd_text = f"Role: {job_role}\nExperience: {min_exp} years\nEducation: {min_edu}\nKey Skills: {key_skills}"
#     elif form_type == "Upload Word File":
#         jd_file = st.file_uploader("Upload JD as Word file (.docx)", type=["docx"], key="jd_file")
#         if jd_file:
#             import docx
#             doc = docx.Document(jd_file)
#             jd_text = "\n".join([para.text for para in doc.paragraphs])
#     return jd_text


# import streamlit as st

# def job_form(pre_filled=""):
#     st.subheader("Job Description Input")
#     form_type = st.radio(
#         "How would you like to provide the Job Description?",
#         ["Paragraph", "Form Fields", "Upload Word File"]
#     )

#     jd_text = ""
#     job_role = ""
#     min_exp = 0
#     min_edu = ""
#     key_skills = []

#     if form_type == "Paragraph":
#         jd_text = st.text_area("Paste Job Description (JD) as a paragraph", value=pre_filled)

#     elif form_type == "Form Fields":
#         roles = [
#             "Software Engineer",
#             "Data Analyst",
#             "Sales Executive",
#             "Machine Learning Engineer",
#             "Backend Developer",
#             "Frontend Developer",
#             "Business Analyst",
#             "Other"
#         ]
#         selected_role = st.selectbox("Job Role/Title", roles)

#         if selected_role == "Other":
#             job_role = st.text_input("Enter custom job role", value="")
#         else:
#             job_role = selected_role

#         min_exp = st.number_input("Minimum Years of Experience", min_value=0, max_value=50, value=2)
#         min_edu = st.selectbox("Minimum Education", ["Any", "Diploma", "Bachelor's", "Master's", "PhD"])
#         key_skills = st.text_input("Key Skills (comma separated)")

#         jd_text = (
#             f"Role: {job_role}\n"
#             f"Experience: {min_exp} years\n"
#             f"Education: {min_edu}\n"
#             f"Key Skills: {key_skills}"
#         )

#     elif form_type == "Upload Word File":
#         jd_file = st.file_uploader("Upload JD as Word file (.docx)", type=["docx"], key="jd_file")
#         if jd_file:
#             import docx
#             doc = docx.Document(jd_file)
#             jd_text = "\n".join([para.text for para in doc.paragraphs])

#     return jd_text

# def build_jd_text(role=None, experience_years=None, education=None, key_skills=None):
#     parts = []
#     if role:
#         parts.append(f"Role: {role}")
#     if experience_years is not None:
#         parts.append(f"Experience: {experience_years} years")
#     if education:
#         parts.append(f"Education: {education}")
#     if key_skills:
#         parts.append(f"Key Skills: {', '.join(key_skills)}")
#     return "\n".join(parts)
