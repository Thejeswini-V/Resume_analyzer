import streamlit as st
from io import BytesIO
from docx import Document
from PyPDF2 import PdfReader
import re
import hashlib
def extract_text(file_data,filename):
    ext=filename.split('.')[-1].lower()
    if ext=='pdf':
        reader=PdfReader(BytesIO(file_data))
        return "\n".join(page.extract_text() for page in reader.pages if page.extract_text())
    elif ext=='docx':
        doc=Document(BytesIO(file_data))
        return "\n".join(p.text for p in doc.paragraphs)
    else:
        try:
            return file_data.decode('utf-8')
        except:
            return ""
def parse_experience(text):
    m=re.search(r"(\d+)\s*(year|yr)s?",text.lower())
    if m:
        return int(m.group(1))
    if "fresher" in text.lower():
        return 0
    return 0
def weighted_score(jd,resume,exp_yrs,edu_score,certs,w=None):
    if w is None:
        w={'skills':0.5,'experience':0.3,'education':0.15,'certifications':0.05}
    jd_words=set(jd.lower().split())
    resume_words=set(resume.lower().split())
    skills_score=len(jd_words.intersection(resume_words))/max(len(jd_words),1)
    exp_score=min(exp_yrs,10)/10
    cert_score=min(certs,5)/5
    total=(skills_score*w['skills']+exp_score*w['experience']+edu_score*w['education']+cert_score*w['certifications'])
    return round(total*100,2)
def stickiness(exp):
    return 0.6 if exp>=3 else 0.4 if exp>=1 else 0.3
ed_scores={'bachelor':0.5,'master':0.75,'phd':1.0}
DEFAULT_EDU='bachelor'
def normalize_text(text):
    return ' '.join(text.lower().split())
def hash_text(text):
    normalized=normalize_text(text)
    return hashlib.md5(normalized.encode('utf-8')).hexdigest()
st.title("HR Bot")
jd_file=st.file_uploader("Upload Job Description",type=['pdf','docx','txt'])
resume_files=st.file_uploader("Upload Resumes (multiple)",type=['pdf','docx','txt'],accept_multiple_files=True)
if jd_file and resume_files:
    jd_text=extract_text(jd_file.read(),jd_file.name)
    if not jd_text.strip():
        st.error("Unable to extract text from Job Description.")
    else:
        st.header("Job Description Preview")
        st.text_area("Job Description",jd_text,height=200)
        unique_text_hashes=set()
        unique_candidates=[]
        for f in resume_files:
            content=f.read()
            text=extract_text(content,f.name)
            text_hash=hash_text(text)
            if text_hash not in unique_text_hashes:
                unique_text_hashes.add(text_hash)
                exp_years=parse_experience(text)
                edu_score=ed_scores.get(DEFAULT_EDU,0.5)
                certs_input=0
                score=weighted_score(jd_text,text,exp_years,edu_score,certs_input)
                stick=stickiness(exp_years)
                unique_candidates.append({'name':f.name,'resume_text':text,'experience':exp_years,'match_score':score,'stickiness_score':stick})
            else:
                st.warning(f"Duplicate resume text skipped: {f.name}")
        top_candidates=sorted(unique_candidates,key=lambda x:x['match_score'],reverse=True)[:3]
        st.header("Top 3 Candidate Matches")
        for idx,c in enumerate(top_candidates,1):
            st.subheader(f"{idx}. {c['name']}")
            st.markdown(f"**Weighted Match Score:** {c['match_score']}%")
            st.markdown(f"**Experience:** {c['experience']} years")
            st.markdown(f"**Stickiness Score:** {c['stickiness_score']}")
            st.text_area(f"Resume Text ({c['name']})",value=c['resume_text'][:2000],height=200,key=f"resume_{idx}")
            st.markdown("---")
