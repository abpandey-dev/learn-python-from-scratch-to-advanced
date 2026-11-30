# AWS Lambda container image for the churn API.
# The base image includes the Lambda runtime and a local emulator, so the same image runs on your laptop and on AWS.
FROM public.ecr.aws/lambda/python:3.12

COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r ${LAMBDA_TASK_ROOT}/requirements.txt

# Train inside the image so the saved model always matches the installed scikit-learn version.
COPY train.py ${LAMBDA_TASK_ROOT}/
COPY data/ ${LAMBDA_TASK_ROOT}/data/
COPY app/ ${LAMBDA_TASK_ROOT}/app/
RUN cd ${LAMBDA_TASK_ROOT} && python train.py && rm -rf data

COPY lambda_handler.py ${LAMBDA_TASK_ROOT}/
CMD ["lambda_handler.handler"]
