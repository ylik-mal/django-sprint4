
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

User = get_user_model()


def select_posts(posts):
    return posts.select_related(
        'author', 'category', 'location'
    ).annotate(
        comment_count=Count('comments')
    ).order_by('-pub_date')


def filtered_select_posts(posts):
    return select_posts(posts).filter(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    )


def paginate(request, post_list):
    paginator = Paginator(post_list, POSTS_BY_PAGE)
    page_number = request.GET.get('page')
    return paginator.get_page(page_number)


def get_visible_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if request.user == post.author:
        return post

    return get_object_or_404(
        filtered_select_posts(Post.objects),
        pk=post_id
    )


def index(request):
    post_list = filtered_select_posts(Post.objects)
    page_obj = paginate(request, post_list)

    return render(request, 'blog/index.html', {
        'page_obj': page_obj,
        'post_list': page_obj,
    })


def post_detail(request, post_id):
    post = get_visible_post(request, post_id)

    return render(request, 'blog/detail.html', {
        'post': post,
        'form': CommentForm(),
        'comments': post.comments.select_related('author'),
    })


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True
    )

    post_list = filtered_select_posts(category.posts)
    page_obj = paginate(request, post_list)

    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': page_obj,
        'post_list': page_obj,
    })


def profile(request, username):
    profile = get_object_or_404(User, username=username)

    if request.user == profile:
        post_list = select_posts(profile.posts)
    else:
        post_list = filtered_select_posts(profile.posts)

    page_obj = paginate(request, post_list)

    return render(request, 'blog/profile.html', {
        'profile': profile,
        'page_obj': page_obj,
        'post_list': page_obj,
    })


@login_required
def edit_profile(request):
    form = ProfileForm(
        request.POST or None,
        instance=request.user
    )

    if form.is_valid():
        form.save()
        return redirect(
            'blog:profile',
            username=request.user.username
        )

    return render(request, 'blog/user.html', {
        'form': form,
    })


@login_required
def create_post(request):
    form = PostForm(
        request.POST or None,
        request.FILES or None
    )

    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()

        return redirect(
            'blog:profile',
            username=request.user.username
        )

    return render(request, 'blog/create.html', {
        'form': form,
    })


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)

    form = PostForm(
        request.POST or None,
        request.FILES or None,
        instance=post
    )

    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)

    return render(request, 'blog/create.html', {
        'form': form,
        'post': post,
    })


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if request.user != post.author:
        return redirect('blog:post_detail', post_id=post_id)

    if request.method == 'POST':
        post.delete()
        return redirect(
            'blog:profile',
            username=request.user.username
        )

    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post),
        'post': post,
    })


@login_required
def add_comment(request, post_id):
    post = get_visible_post(request, post_id)

    if request.method == 'POST':
        form = CommentForm(request.POST)

        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.post = post
            comment.save()

    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id
    )

    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)

    get_visible_post(request, post_id)

    form = CommentForm(
        request.POST or None,
        instance=comment
    )

    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)

    return render(request, 'blog/comment.html', {
        'form': form,
        'comment': comment,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id
    )

    if request.user != comment.author:
        return redirect('blog:post_detail', post_id=post_id)

    get_visible_post(request, post_id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)

    return render(request, 'blog/comment.html', {
        'comment': comment,
    })
