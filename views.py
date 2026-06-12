from rest_framework import generics, status, filters
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth.models import User, Group
from django.shortcuts import get_object_or_404
from .models import Category, MenuItem, Cart, Order, OrderItem
from .serializers import (
    CategorySerializer, MenuItemSerializer, CartSerializer,
    OrderSerializer, UserSerializer
)
from rest_framework import serializers as drf_serializers


# Category views
class CategoriesView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return []


# Menu Items views
class MenuItemsView(generics.ListCreateAPIView):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    filter_backends = [filters.OrderingFilter, filters.SearchFilter]
    ordering_fields = ['price', 'title']
    search_fields = ['title', 'category__title']

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return []

    def get_queryset(self):
        queryset = MenuItem.objects.all()
        category_name = self.request.query_params.get('category')
        if category_name:
            queryset = queryset.filter(category__title__iexact=category_name)
        return queryset


class SingleMenuItemView(generics.RetrieveUpdateDestroyAPIView):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminUser()]
        return []


# Manager group management
@api_view(['GET', 'POST'])
@permission_classes([IsAdminUser])
def managers(request):
    if request.method == 'GET':
        managers_group, created = Group.objects.get_or_create(name='Manager')
        users = managers_group.user_set.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    if request.method == 'POST':
        username = request.data.get('username')
        if username:
            user = get_object_or_404(User, username=username)
            managers_group, created = Group.objects.get_or_create(name='Manager')
            managers_group.user_set.add(user)
            return Response(
                {'message': f'User {username} added to Manager group'},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {'message': 'Username is required'},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['DELETE'])
@permission_classes([IsAdminUser])
def remove_manager(request, userId):
    user = get_object_or_404(User, pk=userId)
    managers_group = Group.objects.get(name='Manager')
    managers_group.user_set.remove(user)
    return Response(
        {'message': f'User {user.username} removed from Manager group'},
        status=status.HTTP_200_OK
    )


# Delivery crew group management
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def delivery_crew(request):
    # Only managers and admins can manage delivery crew
    if not request.user.groups.filter(name='Manager').exists() and not request.user.is_staff:
        return Response(
            {'message': 'You are not authorized'},
            status=status.HTTP_403_FORBIDDEN
        )

    if request.method == 'GET':
        delivery_group, created = Group.objects.get_or_create(name='Delivery crew')
        users = delivery_group.user_set.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    if request.method == 'POST':
        username = request.data.get('username')
        if username:
            user = get_object_or_404(User, username=username)
            delivery_group, created = Group.objects.get_or_create(name='Delivery crew')
            delivery_group.user_set.add(user)
            return Response(
                {'message': f'User {username} added to Delivery crew group'},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {'message': 'Username is required'},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_delivery_crew(request, userId):
    if not request.user.groups.filter(name='Manager').exists() and not request.user.is_staff:
        return Response(
            {'message': 'You are not authorized'},
            status=status.HTTP_403_FORBIDDEN
        )
    user = get_object_or_404(User, pk=userId)
    delivery_group = Group.objects.get(name='Delivery crew')
    delivery_group.user_set.remove(user)
    return Response(
        {'message': f'User {user.username} removed from Delivery crew group'},
        status=status.HTTP_200_OK
    )


# Cart views
class CartView(generics.ListCreateAPIView, generics.DestroyAPIView):
    serializer_class = CartSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        menuitem_id = self.request.data.get('menuitem_id')
        menuitem = get_object_or_404(MenuItem, pk=menuitem_id)
        quantity = int(self.request.data.get('quantity', 1))
        unit_price = menuitem.price
        price = unit_price * quantity
        serializer.save(
            user=self.request.user,
            unit_price=unit_price,
            price=price
        )

    def delete(self, request, *args, **kwargs):
        Cart.objects.filter(user=request.user).delete()
        return Response(
            {'message': 'All cart items deleted'},
            status=status.HTTP_200_OK
        )


# Order views
class OrdersView(generics.ListCreateAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Order.objects.all()
        elif user.groups.filter(name='Manager').exists():
            return Order.objects.all()
        elif user.groups.filter(name='Delivery crew').exists():
            return Order.objects.filter(delivery_crew=user)
        return Order.objects.filter(user=user)

    def perform_create(self, serializer):
        cart_items = Cart.objects.filter(user=self.request.user)
        if not cart_items.exists():
            raise drf_serializers.ValidationError('Cart is empty')

        total = sum(item.price for item in cart_items)
        order = serializer.save(user=self.request.user, total=total)

        for cart_item in cart_items:
            OrderItem.objects.create(
                order=order,
                menuitem=cart_item.menuitem,
                quantity=cart_item.quantity,
                unit_price=cart_item.unit_price,
                price=cart_item.price,
            )

        cart_items.delete()


class SingleOrderView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff or user.groups.filter(name='Manager').exists():
            return Order.objects.all()
        elif user.groups.filter(name='Delivery crew').exists():
            return Order.objects.filter(delivery_crew=user)
        return Order.objects.filter(user=user)

    def partial_update(self, request, *args, **kwargs):
        order = self.get_object()
        user = request.user

        # Managers can assign delivery crew and update status
        if user.is_staff or user.groups.filter(name='Manager').exists():
            delivery_crew_id = request.data.get('delivery_crew')
            if delivery_crew_id:
                delivery_user = get_object_or_404(User, pk=delivery_crew_id)
                order.delivery_crew = delivery_user
            if 'status' in request.data:
                order.status = request.data.get('status')
            if 'featured' in request.data:
                # Managers can update item of the day via featured field
                pass
            order.save()
            serializer = self.get_serializer(order)
            return Response(serializer.data)

        # Delivery crew can only update status
        if user.groups.filter(name='Delivery crew').exists():
            if 'status' in request.data:
                order.status = request.data.get('status')
                order.save()
                serializer = self.get_serializer(order)
                return Response(serializer.data)
            return Response(
                {'message': 'Delivery crew can only update order status'},
                status=status.HTTP_403_FORBIDDEN
            )

        return Response(
            {'message': 'You are not authorized to update this order'},
            status=status.HTTP_403_FORBIDDEN
        )

    def destroy(self, request, *args, **kwargs):
        if not request.user.is_staff and not request.user.groups.filter(name='Manager').exists():
            return Response(
                {'message': 'You are not authorized'},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)
