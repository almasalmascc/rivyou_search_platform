import difflib
from datetime import datetime, timezone
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from rest_framework import status, generics
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from api.models import Product, BlacklistedToken
from api.serializers import ProductSerializer


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')

        if not username or not email or not password:
            return Response({'error': 'All fields are required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            validate_email(email)
        except ValidationError:
            return Response({'error': 'Invalid email format'}, status=status.HTTP_400_BAD_REQUEST)

        if len(password) < 8:
            return Response({'error': 'Password must be at least 8 characters long'}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(username=username).exists():
            return Response({'error': 'Username already exists'}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(username=username, email=email, password=password)
        refresh = RefreshToken.for_user(user)

        return Response({
            'id': user.id,
            'username': user.username,
            'token': str(refresh.access_token)
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')

        user = User.objects.filter(username=username).first()
        if user and user.check_password(password):
            refresh = RefreshToken.for_user(user)
            return Response({
                'token': str(refresh.access_token),
                'user': {
                    'id': user.id,
                    'username': user.username
                }
            }, status=status.HTTP_200_OK)

        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return Response({'error': 'No token provided'}, status=status.HTTP_400_BAD_REQUEST)

        token_str = auth_header.split(' ')[1]
        try:
            token = AccessToken(token_str)
            jti = token.get('jti')
            exp = token.get('exp')
            expires_at = datetime.fromtimestamp(exp, tz=timezone.utc) if exp else datetime.now(timezone.utc)

            BlacklistedToken.objects.get_or_create(
                jti=jti,
                defaults={'token': token_str, 'expires_at': expires_at}
            )
            return Response({'message': 'Logged out successfully'}, status=status.HTTP_200_OK)
        except Exception:
            return Response({'error': 'Invalid token'}, status=status.HTTP_400_BAD_REQUEST)


class ProductDetailView(generics.RetrieveAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]


class CategoryProductListView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        category = self.kwargs['category']
        return Product.objects.filter(category__iexact=category)


class ProductCreateView(generics.CreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAdminUser]


class ProductSearchView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Product.objects.none()

    def list(self, request, *args, **kwargs):
        query = request.query_params.get('q', '').strip().lower()
        limit_param = request.query_params.get('limit', '20')
        category_filter = request.query_params.get('category_filter', '').strip()

        try:
            limit = int(limit_param)
        except ValueError:
            limit = 20

        if not query:
            return Response({"query": query, "total_results": 0, "results": []})

        base_queryset = Product.objects.all()
        if category_filter:
            base_queryset = base_queryset.filter(category__iexact=category_filter)

        categories_in_db = ["smartphones", "chargers", "back covers"]
        
        all_tags = set()
        products_for_tags = Product.objects.values_list('tags', flat=True)
        for tag_list in products_for_tags:
            if isinstance(tag_list, list):
                for t in tag_list:
                    all_tags.add(t.lower())

        fuzzy_query_terms = [query]
        close_cats = difflib.get_close_matches(query, categories_in_db, n=1, cutoff=0.75)
        if close_cats:
            fuzzy_query_terms.append(close_cats[0])
            
        close_tags = difflib.get_close_matches(query, list(all_tags), n=3, cutoff=0.8)
        fuzzy_query_terms.extend(close_tags)
        
        fuzzy_query_terms = list(dict.fromkeys(fuzzy_query_terms))

        q_filter = Q()
        for term in fuzzy_query_terms:
            q_filter |= Q(category__icontains=term)
            q_filter |= Q(tags__icontains=term)
            q_filter |= Q(product_name__icontains=term)
            q_filter |= Q(product_description__icontains=term)
            
        matched_qs = base_queryset.filter(q_filter)
        results_list = list(matched_qs)
        scored_results = []

        for prod in results_list:
            p_category = prod.category.lower()
            p_tags = [t.lower() for t in prod.tags]
            p_name = prod.product_name.lower()
            p_desc = prod.product_description.lower()

            best_score = -1.0
            best_reason = ""

            for term in fuzzy_query_terms:
                cat_match = (term == p_category or term in p_category)
                tag_exact = any(t == term for t in p_tags)
                tag_partial = any(term in t for t in p_tags) if len(term) >= 4 else False
                name_match = (term in p_name)
                desc_match = (term in p_desc)

                if cat_match:
                    matching_tags_count = sum(1 for t in p_tags if term in t)
                    score = 0.80 + min(matching_tags_count * 0.02, 0.19)
                    reason = "Category match"
                elif tag_exact or tag_partial:
                    if tag_exact:
                        score = 0.65
                        reason = f"Tag match ({term})"
                    else:
                        score = 0.55
                        reason = f"Tag match ({term})"
                elif name_match or desc_match:
                    if name_match:
                        score = 0.35
                    else:
                        score = 0.25
                    reason = "Name or description match"
                else:
                    continue

                if term != query:
                    ratio = difflib.SequenceMatcher(None, query, term).ratio()
                    score = score * ratio
                    reason = f"Fuzzy {reason} (corrected from '{query}')"

                if score > best_score:
                    best_score = score
                    best_reason = reason

            if best_score > 0:
                prod.relevance_score = round(best_score, 2)
                prod.rank_reason = best_reason
                scored_results.append(prod)

        scored_results.sort(key=lambda x: (-x.relevance_score, x.id))
        total_results = len(scored_results)
        paginated_results = scored_results[:limit]

        serializer = self.get_serializer(paginated_results, many=True)
        return Response({
            "query": query,
            "total_results": total_results,
            "results": serializer.data
        })


from django.views.generic import TemplateView

class IndexView(TemplateView):
    template_name = 'index.html'