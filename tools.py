#定义工具
from typing import List, Dict, Any
from langchain_core.tools import StructuredTool
import random

# 全局变量存储查询结果，实现工具间数据共享
available_tickets = []

def search_train_ticket(
    origin: str,
    destination: str,
    date: str,
    departure_time_start: str = "00:00",
    departure_time_end: str = "23:59"
) -> Dict[str, Any]:
    """按指定条件查询火车票，返回符合条件的车次供用户选择"""
    global available_tickets
    
    # 模拟根据查询条件筛选的火车票数据
    all_tickets = [
        {
            "train_number": "G1234",
            "origin": '上海',
            "destination": '杭州',
            "departure_time": f"{date} 13:00",
            "arrival_time": f"{date} 14:00",
            "duration": "4小时",
            "price": "553.50",
            "seat_type": "商务座",
            "remaining_seats": 15
        },
        {
            "train_number": "G5678", 
            "origin": '北京',
            "destination": '上海',
            "departure_time": f"{date} 9:30",
            "arrival_time": f"{date} 11:30", 
            "duration": "4小时",
            "price": "350.50",
            "seat_type": "一等座",
            "remaining_seats": 23
        },
        {
            "train_number": "G9012",
            "origin": '北京',
            "destination":'杭州',
            "departure_time": f"{date} 19:00",
            "arrival_time": f"{date} 23:00",
            "duration": "4小时", 
            "price": "234.50",
            "seat_type": "二等座",
            "remaining_seats": 50
        },
        {
            "train_number": "D3456",
            "origin": '杭州',
            "destination": '南京',
            "departure_time": f"{date} 10:15",
            "arrival_time": f"{date} 15:45",
            "duration": "5小时30分",
            "price": "180.00",
            "seat_type": "二等座",
            "remaining_seats": 8
        },
        {
            "train_number": "K7890",
            "origin": '北京',
            "destination": '杭州',
            "departure_time": f"{date} 22:00",
            "arrival_time": f"{date} 23:00",
            "duration": "8小时15分",
            "price": "120.50",
            "seat_type": "硬座",
            "remaining_seats": 35
        }
    ]
    
    filtered_tickets = []
    for ticket in all_tickets:
        if ticket["origin"] == origin and ticket["destination"] == destination:
            departure_hour_minute = ticket["departure_time"].split()[1]
            departure_hour = int(departure_hour_minute.split(":")[0])
            start_hour = int(departure_time_start.split(":")[0])
            end_hour = int(departure_time_end.split(":")[0])
            
            if start_hour <= departure_hour <= end_hour:
                filtered_tickets.append(ticket)

    available_tickets = filtered_tickets
    
    if not filtered_tickets:
        return {
            "result": "empty",
            "message": f"在指定时间段内未找到从{origin}到{destination}的车次",
            "tickets": [],
            "instruction": "请调整查询条件重新搜索"
        }
    
    return {
        "result": "success",
        "message": f"查询到{len(filtered_tickets)}个符合条件的车次",
        "tickets": filtered_tickets,
        "instruction": "请向用户展示以上车次信息，让用户选择要购买的车次号"
    }

def purchase_train_ticket(
        train_number: str,
) -> Dict[str, Any]:
    """根据用户选择的车次号购买火车票"""
    global available_tickets
    
    if not available_tickets:
        return {
            "result": "error",
            "message": "请先查询火车票再进行购买",
            "data": None
        }
    
    selected_ticket = None
    for ticket in available_tickets:
        if ticket["train_number"] == train_number:
            selected_ticket = ticket
            break
    
    if not selected_ticket:
        return {
            "result": "error", 
            "message": f"车次 {train_number} 不在当前查询结果中，请重新查询或选择其他车次",
            "available_trains": [t["train_number"] for t in available_tickets],
            "data": None
        }
    
    if selected_ticket["remaining_seats"] <= 0:
        return {
            "result": "error",
            "message": f"车次 {train_number} 已售罄，请选择其他车次",
            "data": None
        }
    
    success_rate = 0.85
    
    if random.random() < success_rate:
        seat_number = f"{random.randint(1,18)}-{random.randint(1,20)}{random.choice(['A','B','C','D','F'])}"
        order_id = f"ORDER{random.randint(100000,999999)}"
        
        selected_ticket["remaining_seats"] -= 1
        
        return {
            "result": "success",
            "message": "火车票购买成功！",
            "data": {
                "order_id": order_id,
                "train_number": selected_ticket["train_number"],
                "origin": selected_ticket["origin"], 
                "destination": selected_ticket["destination"],
                "departure_time": selected_ticket["departure_time"],
                "arrival_time": selected_ticket["arrival_time"],
                "duration": selected_ticket["duration"],
                "seat_type": selected_ticket["seat_type"],
                "seat_number": seat_number,
                "price": selected_ticket["price"],
                "purchase_time": "2024-06-01 10:30:00",
                "payment_status": "已支付"
            }
        }
    else:
        error_reasons = [
            "网络连接超时，请重试",
            "车票已被其他用户抢购，请选择其他车次",
            "支付系统繁忙，请稍后重试", 
            "系统维护中，暂时无法购买"
        ]
        
        return {
            "result": "error",
            "message": f"购买失败：{random.choice(error_reasons)}",
            "data": None
        }
        
def ticket_status(id_number: str) -> Dict[str, Any]:
    """根据身份证号查询火车票订单状态，并返回详细信息"""
    
    all_orders = [
        {
            "id_number": "123456789101112132",
            "order_id": "ORDER567890",
            "train_number": "G1234",
            "origin": "上海",
            "destination": "杭州",
            "departure_time": "2024-06-03 13:00",
            "arrival_time": "2024-06-03 14:00",
            "duration": "4小时",
            "seat_type": "商务座",
            "seat_number": "10-5A",
            "price": "553.50",
            "purchase_time": "2024-06-02 15:00:00",
            "payment_status": "已支付"
        },
        {
            "id_number": "123456789101112132",
            "order_id": "ORDER123456",
            "train_number": "G5678",
            "origin": "北京",
            "destination": "上海",
            "departure_time": "2024-06-01 09:30",
            "arrival_time": "2024-06-01 11:30",
            "duration": "4小时",
            "seat_type": "一等座",
            "seat_number": "5-12B",
            "price": "350.50",
            "purchase_time": "2024-05-30 08:00:00",
            "payment_status": "已支付"
        },
        {
            "id_number": "987654321098765432",
            "order_id": "ORDER987654",
            "train_number": "K7890",
            "origin": "北京",
            "destination": "上海",
            "departure_time": "2024-06-05 22:30",
            "arrival_time": "2024-06-06 06:45",
            "duration": "8小时15分",
            "seat_type": "硬座",
            "seat_number": "1-30C",
            "price": "120.50",
            "purchase_time": "2024-06-04 11:00:00",
            "payment_status": "待支付"
        }
    ]

    user_orders = [order for order in all_orders if order["id_number"] == id_number]

    if not user_orders:
        return {
            "result": "empty",
            "message": f"未查询到身份证号为{id_number}的订单。",
            "data": []
        }

    return {
        "result": "success",
        "message": f"查询到身份证号{id_number[:4]}****{id_number[-4:]}的{len(user_orders)}个订单。",
        "data": user_orders
    }

search_train_ticket_tool = StructuredTool.from_function(
    func=search_train_ticket,
    name="查询火车票",
    description="查询指定条件的火车票，返回符合条件的车次列表供用户选择。需要提供出发地、目的地、日期和时间范围。",
)

purchase_train_ticket_tool = StructuredTool.from_function(
    func=purchase_train_ticket,
    name="购买火车票", 
    description="根据用户选择的车次号购买火车票。注意：只能购买最近一次查询结果中的车次，需要用户明确指定要购买的车次号。",
)

ticket_status_tool = StructuredTool.from_function(
    func= ticket_status,
    name="查询订单状态",
    description="根据订单号查询火车票订单的当前状态。",
)

finish_placeholder = StructuredTool.from_function(
    func=lambda: None,
    name="FINISH",
    description="用于表示任务完成的占位符工具"
)
