import face_recognition 
import cv2
from ament_index_python.packages import get_package_share_directory
import os

def main():
    path=os.path.join(get_package_share_directory("demo_python_service"),"resource"+"5d.jpg")
    image=cv2.imread(path)
    face_locations=face_recognition.face_locations(image,number_of_times_to_upsample=1,model="hog")
    for top,right,bottom,left in face_locations:
        cv2.rectangle(image,(left,top),(right,bottom),(100,255,100),2)
    cv2.show("我的5d",image)
    cv2.waitKey()